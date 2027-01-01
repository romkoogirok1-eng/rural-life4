extends Spatial
# Великий світ 2000x2000 м: дані з gen/world.py, підвантаження ділянок навколо гравця
const A = preload("res://scripts/Assets.gd")
const Batch = preload("res://scripts/Batch.gd")
const CELLS = 3            # кожна ділянка 125 м ділиться на 3x3 сектори
const VEG_EXTRA = 50.0     # трава й культури: veg_dist + стільки метрів від гравця
const TREE_EXTRA = 50.0    # детальні дерева: tree_dist + стільки метрів, далі спрощені
const MAX_VERTS = 60000    # більші меші ділимо, щоб не було ривків під час завантаження
var jobs = []              # черга побудови об'єднаних мешів
var lod_focus = Vector3(1e9, 0, 1e9)
var lod_settings = []
var HALF = 1000.0
var CH = 125.0
var N = 16
var GRID = 513
var STEP = 3.90625
var heights : PoolRealArray
var surf : PoolByteArray
var info : Dictionary
var water_y = -0.75
var chunks = {}       # key -> {node, dist}
var low = []          # спрощений рельєф для далеких ділянок
var view_dist = 260.0
var veg_dist = 75.0
var tree_dist = 120.0
var density = 1.0
var queue = []
var focus = Vector3.ZERO
var keep_near = Vector3.ZERO   # гравець/техніка: тут колізії не прибираємо, навіть коли камера зсунута
var sails = []
var decks = []
var road = {}          # плитки 16 м: висота видимого дорожнього полотна, крок 1 м

func _ready():
	info = A.read_bin("res://assets/world/world.bin")
	HALF = info.half
	CH = info.chunk
	N = int(info.n)
	GRID = int(info.grid)
	STEP = info.step
	water_y = info.water_y
	heights = info.heights
	surf = info.surf
	road = info.get("road", {})
	for d in info.decks:
		var pts = []
		for i in range(0, d.size() - 1, 2):
			pts.append(Vector2(d[i], d[i + 1]))
		decks.append({"p": pts, "w": d[d.size() - 1]})
	var data = A.read_bin("res://assets/world/low.bin")
	for i in data.size():
		var mesh = ArrayMesh.new()
		A.arrays_mesh(mesh, data[i], "terrain")
		var mi = MeshInstance.new()
		mi.mesh = mesh
		mi.cast_shadow = GeometryInstance.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		low.append(mi)

# ---------- запити ----------
func ground(x: float, z: float) -> float:
	var fx = clamp((x + HALF) / STEP, 0.0, GRID - 1.001)
	var fz = clamp((z + HALF) / STEP, 0.0, GRID - 1.001)
	var i = int(fx)
	var j = int(fz)
	var u = fx - i
	var v = fz - j
	var a = heights[j * GRID + i]
	var c = heights[(j + 1) * GRID + i + 1]
	if u >= v:
		var b = heights[j * GRID + i + 1]
		return a + (b - a) * u + (c - b) * v
	var d = heights[(j + 1) * GRID + i]
	return a + (c - d) * u + (d - a) * v

func on_deck(x: float, z: float) -> bool:
	var p = Vector2(x, z)
	for d in decks:
		var pts = d.p
		if p.distance_squared_to(pts[0]) > 6400.0:
			continue
		for i in range(pts.size() - 1):
			if Geometry.get_closest_point_to_segment_2d(p, pts[i], pts[i + 1]).distance_to(p) < d.w:
				return true
	return false

func height(x: float, z: float) -> float:
	var g = ground(x, z)
	var r = road_height(x, z, g)
	if g < 0.3 and on_deck(x, z):
		return max(r, 0.36)
	return r

# білінійна висота дорожнього полотна; поза дорогою повертає g
func road_height(x: float, z: float, g: float) -> float:
	var fx = clamp(x + HALF, 0.0, 2.0 * HALF - 0.001)
	var fz = clamp(z + HALF, 0.0, 2.0 * HALF - 0.001)
	var tx = int(fx) / 16
	var tz = int(fz) / 16
	var t = road.get(tz * 125 + tx)
	if t == null:
		return g
	var i = int(fx) - tx * 16
	var j = int(fz) - tz * 16
	var k = j * 17 + i
	var a = t[k]
	var b = t[k + 1]
	var c = t[k + 17]
	var d = t[k + 18]
	if a < -999.0 and b < -999.0 and c < -999.0 and d < -999.0:
		return g
	var u = fx - int(fx)
	var v = fz - int(fz)
	return max(g, lerp(lerp(a if a > -999.0 else g, b if b > -999.0 else g, u),
		lerp(c if c > -999.0 else g, d if d > -999.0 else g, u), v))

func passable(x: float, z: float) -> bool:
	if abs(x) > HALF - 14 or abs(z) > HALF - 14:
		return false
	return ground(x, z) > water_y - 0.15 or on_deck(x, z)

func surface(x: float, z: float) -> int:
	var i = int(clamp((x + HALF) / 4.0, 0, 499))
	var j = int(clamp((z + HALF) / 4.0, 0, 499))
	return surf[j * 500 + i]

# ---------- підвантаження ----------
func key(cx, cz):
	return cz * N + cx

func chunk_dist(cx, cz, p: Vector3) -> float:
	var x0 = -HALF + cx * CH
	var z0 = -HALF + cz * CH
	var dx = max(max(x0 - p.x, 0.0), p.x - x0 - CH)
	var dz = max(max(z0 - p.z, 0.0), p.z - z0 - CH)
	return Vector2(dx, dz).length()

func category(name: String) -> String:
	if name.begins_with("card_") or name.begins_with("crop_"):
		return "veg"
	if name.begins_with("tree_"):
		return "tree"
	if name.begins_with("bush_") or name.begins_with("fence_") or name.begins_with("sign_") or name in ["pole", "lamp", "bench", "barrel", "rock_1", "hay_round", "gate_green", "gate_brown"]:
		return "small"
	return "big"

func _exit_tree():
	for c in chunks.values():
		for cell in c.cells:
			cell.job.clear()
		c.small.job.clear()
		c.big_cell.job.clear()
	jobs.clear()

func update_streaming(p: Vector3, delta: float):
	focus = p
	for i in range(sails.size() - 1, -1, -1):
		if is_instance_valid(sails[i]):
			sails[i].rotate_z(delta * 0.5)
		else:
			sails.remove(i)
	var want = []
	var c0 = int((p.x + HALF) / CH)
	var c1 = int((p.z + HALF) / CH)
	var r = int(view_dist / CH) + 2
	for cz in range(max(0, c1 - r), min(N, c1 + r + 1)):
		for cx in range(max(0, c0 - r), min(N, c0 + r + 1)):
			var d = chunk_dist(cx, cz, p)
			if d <= view_dist and not chunks.has(key(cx, cz)):
				want.append([d, cx, cz])
	for k in chunks.keys():
		var c = chunks[k]
		c.dist = chunk_dist(c.cx, c.cz, p)
		if c.dist > view_dist + 50.0:
			c.dead = true
			# розірвати взаємні посилання "сектор <-> завдання", інакше пам'ять не звільниться
			for cell in c.cells:
				cell.job.clear()
			c.small.job.clear()
			c.big_cell.job.clear()
			c.node.queue_free()
			low[k].visible = true
			chunks.erase(k)
	if queue.empty() and not want.empty():
		want.sort_custom(self, "nearest")
		start_chunk(want[0][1], want[0][2])
	var t0 = OS.get_ticks_usec()
	while not queue.empty() and OS.get_ticks_usec() - t0 < 4000:
		step_queue()
	# рівні деталізації перераховуємо, лише коли щось змінилося
	var now = [veg_dist, tree_dist, density]
	if now != lod_settings:
		if lod_settings.size() == 3 and lod_settings[2] != density:
			for c in chunks.values():
				for cell in c.cells:
					drop(cell, "veg")
		lod_settings = now
		lod_focus = Vector3(1e9, 0, 1e9)
	var moved = p.distance_to(lod_focus) > 2.0
	if moved:
		lod_focus = p
	for c in chunks.values():
		if moved or c.dirty:
			apply_lod(c)
	var t1 = OS.get_ticks_usec()
	while not jobs.empty() and OS.get_ticks_usec() - t1 < 3000:
		step_job(next_job())

func nearest(a, b):
	return a[0] < b[0]

func load_now(p: Vector3, radius: float):
	focus = p
	keep_near = p
	for cz in N:
		for cx in N:
			if chunk_dist(cx, cz, p) <= radius and not chunks.has(key(cx, cz)):
				start_chunk(cx, cz)
	while not queue.empty():
		step_queue()
	for c in chunks.values():
		c.dist = chunk_dist(c.cx, c.cz, p)
		apply_lod(c)
	# одразу будуємо лише ближнє, решта довантажиться за кілька кадрів
	while not jobs.empty():
		var j = next_job()
		if j == null or j.pri > 40.0:
			break
		step_job(j)
	for c in chunks.values():
		apply_lod(c)

func start_chunk(cx, cz):
	var data = A.read_bin("res://assets/world/c%d_%d.bin" % [cx, cz])
	var node = Spatial.new()
	node.visible = false
	add_child(node)
	var c = {"node": node, "cx": cx, "cz": cz, "dist": chunk_dist(cx, cz, focus), "data": data,
		"cells": [], "small": {}, "big": null, "big_items": {}, "big_cell": {}, "dirty": true, "dead": false, "ready": false}
	var w = CH / CELLS
	for i in CELLS * CELLS:
		var x0 = -HALF + cx * CH + (i % CELLS) * w
		var z0 = -HALF + cz * CH + int(i / CELLS) * w
		c.cells.append({"x": x0, "z": z0, "veg": {}, "tree": {}, "col": {}, "node": {}, "job": {}, "body": null})
	c.big = Spatial.new()
	node.add_child(c.big)
	# "small" тримаємо як один сектор на всю ділянку
	c.small = {"x": -HALF + cx * CH, "z": -HALF + cz * CH, "small": {}, "node": {}, "job": {}}
	c.big_cell = {"x": c.small.x, "z": c.small.z, "big": c.big_items, "node": {}, "job": {}}
	chunks[key(cx, cz)] = c
	queue.append(["terrain", c, data.terrain])
	for m in data.mesh:
		queue.append(["mesh", c, m])
	for name in data.inst:
		queue.append(["inst", c, name])
	queue.append(["done", c, null])

func step_queue():
	var t = queue.pop_front()
	var c = t[1]
	if c.dead:
		return
	match t[0]:
		"terrain", "mesh":
			var mesh = ArrayMesh.new()
			var mat = "terrain" if t[0] == "terrain" else t[2].m
			A.arrays_mesh(mesh, t[2], mat)
			var mi = MeshInstance.new()
			mi.mesh = mesh
			if not mat in ["paint", "stone", "planks"]:
				mi.cast_shadow = GeometryInstance.SHADOW_CASTING_SETTING_OFF
			c.node.add_child(mi)
		"inst":
			add_instances(c, t[2], c.data.inst[t[2]])
		"done":
			c.ready = true
			c.dirty = true
			c.node.visible = true
			low[key(c.cx, c.cz)].visible = false

func make_multi(parent, mesh, list: PoolRealArray):
	var mm = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	var n = list.size() / 5
	mm.instance_count = n
	for i in n:
		var k = i * 5
		var basis = Basis(Vector3.UP, list[k + 3]).scaled(Vector3.ONE * list[k + 4])
		mm.set_instance_transform(i, Transform(basis, Vector3(list[k], list[k + 1], list[k + 2])))
	var node = MultiMeshInstance.new()
	node.multimesh = mm
	parent.add_child(node)

func cell_of(c, x: float, z: float) -> int:
	var w = CH / CELLS
	var i = int(clamp((x - (-HALF + c.cx * CH)) / w, 0, CELLS - 1))
	var j = int(clamp((z - (-HALF + c.cz * CH)) / w, 0, CELLS - 1))
	return j * CELLS + i

func add_to(dict: Dictionary, name: String, value: int):
	if not dict.has(name):
		dict[name] = []
	dict[name].append(value)

func add_instances(c, name: String, list: PoolRealArray):
	if name == "card_grass":
		return        # траву прибрано: не будуємо й не малюємо
	var cat = category(name)
	var n = list.size() / 5
	if not A.model(name).col.empty():
		for i in n:
			add_to(c.cells[cell_of(c, list[i * 5], list[i * 5 + 2])].col, name, i)
	if name == "windmill":
		for k in range(0, list.size(), 5):
			var w = A.spawn(name, c.big)
			w.translation = Vector3(list[k], list[k + 1], list[k + 2])
			w.rotation.y = list[k + 3]
			if w.has_node("sails"):
				sails.append(w.get_node("sails"))
		return
	match cat:
		"big":
			# будівлі об'єднуємо за матеріалом: у GLES2 кожна окрема копія — окремі команди малювання
			for i in n:
				add_to(c.big_items, name, i)
		"small":
			for i in n:
				add_to(c.small.small, name, i)
		"tree":
			for i in n:
				add_to(c.cells[cell_of(c, list[i * 5], list[i * 5 + 2])].tree, name, i)
		"veg":
			# зберігаємо порядковий номер у перемішаному порядку, як для густоти раніше
			for i in n:
				var k = ((i * 7919) % n) * 5
				add_to(c.cells[cell_of(c, list[k], list[k + 2])].veg, name, i)

# ---------- об'єднані меші ----------
func rect_dist(x0: float, z0: float, w: float) -> float:
	var dx = max(max(x0 - focus.x, 0.0), focus.x - x0 - w)
	var dz = max(max(z0 - focus.z, 0.0), focus.z - z0 - w)
	return Vector2(dx, dz).length()

func request(c, cell, group: String, pri: float):
	if cell.node.has(group) or cell.job.has(group):
		if cell.job.has(group):
			cell.job[group].pri = pri
		return
	var items = cell.tree if group.begins_with("tree") else cell[group]
	if items.empty():
		return
	var node = Spatial.new()
	node.visible = false
	node.translation = Vector3(cell.x, 0, cell.z)
	c.node.add_child(node)
	var job = {"c": c, "cell": cell, "group": group, "node": node, "pri": pri, "names": items.keys(),
		"ni": 0, "ii": 0, "batches": {}, "dead": false}
	cell.job[group] = job
	jobs.append(job)

func drop(cell, group: String):
	if cell.job.has(group):
		cell.job[group].dead = true
		cell.job[group].node.queue_free()
		cell.job.erase(group)
	if cell.node.has(group):
		cell.node[group].queue_free()
		cell.node.erase(group)

func next_job():
	var best = null
	for i in range(jobs.size() - 1, -1, -1):
		var j = jobs[i]
		if j.dead or j.c.dead:
			jobs.remove(i)
		elif best == null or j.pri < best.pri:
			best = j
	return best

func flush(job, mat: String):
	var b = job.batches[mat]
	var mi = MeshInstance.new()
	mi.mesh = b.mesh(A.batch_material(mat))
	if job.group in ["veg", "tree_lod", "small"]:
		mi.cast_shadow = GeometryInstance.SHADOW_CASTING_SETTING_OFF
	job.node.add_child(mi)
	job.batches.erase(mat)

# один невеликий крок побудови (приблизно кілька мілісекунд)
func step_job(job):
	if job == null:
		return
	var items = job.cell.tree if job.group.begins_with("tree") else job.cell[job.group]
	if job.ni < job.names.size():
		var name = job.names[job.ni]
		var list = job.c.data.inst[name]
		var ids = items[name]
		var n = list.size() / 5
		var limit = int(n * density)
		var surfaces = A.raw(name + "_lod" if job.group == "tree_lod" else name)
		var origin = job.node.translation
		var done = 0
		while job.ii < ids.size() and done < (2 if job.group == "big" else 32):
			var i = ids[job.ii]
			job.ii += 1
			done += 1
			var k = i * 5
			if job.group == "veg":
				if i >= limit:
					continue
				k = ((i * 7919) % n) * 5
			var yaw = list[k + 3]
			var size = list[k + 4]
			var turn = Basis(Vector3.UP, yaw)
			var xf = Transform(turn.scaled(Vector3.ONE * size), Vector3(list[k], list[k + 1], list[k + 2]) - origin)
			var rot = Transform(turn, Vector3.ZERO)
			for src in surfaces:
				if not job.batches.has(src.m):
					var b = Batch.new()
					b.mat = src.m
					job.batches[src.m] = b
				job.batches[src.m].add(src, xf, rot, size, A.tangents(src, yaw))
				if job.batches[src.m].size() >= MAX_VERTS:
					flush(job, src.m)
		if job.ii >= ids.size():
			job.ni += 1
			job.ii = 0
	elif not job.batches.empty():
		flush(job, job.batches.keys()[0])
	else:
		jobs.erase(job)
		job.cell.job.erase(job.group)
		job.cell.node[job.group] = job.node
		job.c.dirty = true

# ---------- рівні деталізації та колізії ----------
func apply_lod(c):
	if not c.ready:
		return
	c.dirty = false
	var d = c.dist
	var w = CH / CELLS

	request(c, c.big_cell, "big", d - 500.0)
	if c.big_cell.node.has("big"):
		c.big_cell.node.big.visible = true
	var s = c.small
	var show_small = d < tree_dist + 60.0
	if d < tree_dist + 85.0:
		request(c, s, "small", d - 20.0)
	elif d > tree_dist + 120.0:
		drop(s, "small")
	if s.node.has("small"):
		s.node.small.visible = show_small

	for cell in c.cells:
		var cd = rect_dist(cell.x, cell.z, w)

		var veg_limit = veg_dist + VEG_EXTRA
		if d < veg_dist + 20.0 and cd < veg_limit + 15.0:
			request(c, cell, "veg", cd)
		elif cd > veg_limit + 40.0 or d > veg_dist + 45.0:
			drop(cell, "veg")
		if cell.node.has("veg"):
			cell.node.veg.visible = d < veg_dist and cd < veg_limit

		var tree_limit = tree_dist + TREE_EXTRA
		if d < tree_dist + 20.0 and cd < tree_limit + 15.0:
			request(c, cell, "tree", cd - 10.0)
		elif cd > tree_limit + 45.0 or d > tree_dist + 45.0:
			drop(cell, "tree")
		var full = d < tree_dist and cd < tree_limit and cell.node.has("tree")
		if not full:
			request(c, cell, "tree_lod", cd - 1000.0)
		if cell.node.has("tree"):
			cell.node.tree.visible = full
		if cell.node.has("tree_lod"):
			cell.node.tree_lod.visible = not full

		var px = max(max(cell.x - keep_near.x, 0.0), keep_near.x - cell.x - w)
		var pz = max(max(cell.z - keep_near.z, 0.0), keep_near.z - cell.z - w)
		var body_dist = min(cd, Vector2(px, pz).length())
		if body_dist < 55.0 and cell.body == null:
			cell.body = make_body(c, cell)
		elif body_dist > 90.0 and cell.body != null:
			cell.body.queue_free()
			cell.body = null

# колізії там, де гравець хоче щось поставити, навіть якщо це далеко від нього
func ensure_bodies(p: Vector3, radius: float):
	var old = focus
	focus = p
	for c in chunks.values():
		for cell in c.cells:
			if c.ready and cell.body == null and rect_dist(cell.x, cell.z, CH / CELLS) < radius:
				cell.body = make_body(c, cell)
	focus = old

func make_body(c, cell) -> StaticBody:
	var body = StaticBody.new()
	for name in cell.col:
		var list = c.data.inst[name]
		for b in A.model(name).col:
			# як і раніше: масштаб копії впливає лише на зсув коробки
			var shape = BoxShape.new()
			shape.extents = Vector3(b[3], b[4], b[5]) * 0.5
			for i in cell.col[name]:
				var k = i * 5
				var s = CollisionShape.new()
				s.shape = shape
				var basis = Basis(Vector3.UP, list[k + 3])
				s.transform = Transform(basis, Vector3(list[k], list[k + 1], list[k + 2]) + basis.xform(Vector3(b[0], b[1], b[2]) * list[k + 4]))
				body.add_child(s)
	c.node.add_child(body)
	return body

func loading() -> bool:
	return not queue.empty()
