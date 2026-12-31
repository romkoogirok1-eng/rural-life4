extends Spatial
# Великий світ 2000x2000 м: дані з gen/world.py, підвантаження ділянок навколо гравця
const A = preload("res://scripts/Assets.gd")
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
var sails = []
var decks = []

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
	if g < 0.3 and on_deck(x, z):
		return 0.36
	return g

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

func update_streaming(p: Vector3, delta: float):
	focus = p
	for s in sails:
		if is_instance_valid(s):
			s.rotate_z(delta * 0.5)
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
			c.node.queue_free()
			low[k].visible = true
			chunks.erase(k)
	if queue.empty() and not want.empty():
		want.sort_custom(self, "nearest")
		start_chunk(want[0][1], want[0][2])
	var t0 = OS.get_ticks_usec()
	while not queue.empty() and OS.get_ticks_usec() - t0 < 5000:
		step_queue()
	for c in chunks.values():
		apply_lod(c)

func nearest(a, b):
	return a[0] < b[0]

func load_now(p: Vector3, radius: float):
	for cz in N:
		for cx in N:
			if chunk_dist(cx, cz, p) <= radius and not chunks.has(key(cx, cz)):
				start_chunk(cx, cz)
				while not queue.empty():
					step_queue()
	focus = p
	for c in chunks.values():
		c.dist = chunk_dist(c.cx, c.cz, p)
		apply_lod(c)

func start_chunk(cx, cz):
	var data = A.read_bin("res://assets/world/c%d_%d.bin" % [cx, cz])
	var node = Spatial.new()
	node.visible = false
	add_child(node)
	var c = {"node": node, "cx": cx, "cz": cz, "dist": chunk_dist(cx, cz, focus), "groups": {}, "body": null, "data": data}
	for g in ["veg", "tree", "tree_lod", "small", "big"]:
		var s = Spatial.new()
		node.add_child(s)
		c.groups[g] = s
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
	if not is_instance_valid(c.node):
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
			c.node.visible = true
			low[key(c.cx, c.cz)].visible = false
			apply_lod(c)

func make_multi(parent, mesh, list: PoolRealArray, shadows: bool):
	var mm = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	var n = list.size() / 5
	mm.instance_count = n
	# перемішаний порядок, щоб зменшення густоти було рівномірним
	var step = 7919
	for i in n:
		var k = ((i * step) % n) * 5
		var basis = Basis(Vector3.UP, list[k + 3]).scaled(Vector3.ONE * list[k + 4])
		mm.set_instance_transform(i, Transform(basis, Vector3(list[k], list[k + 1], list[k + 2])))
	var node = MultiMeshInstance.new()
	node.multimesh = mm
	if not shadows:
		node.cast_shadow = GeometryInstance.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)

func add_instances(c, name: String, list: PoolRealArray):
	var cat = category(name)
	if name == "windmill":
		for k in range(0, list.size(), 5):
			var w = A.spawn(name, c.groups.big)
			w.translation = Vector3(list[k], list[k + 1], list[k + 2])
			w.rotation.y = list[k + 3]
			if w.has_node("sails"):
				sails.append(w.get_node("sails"))
		return
	for p in A.model(name).parts:
		if p.mesh.get_surface_count() > 0:
			make_multi(c.groups[cat], p.mesh, list, cat != "veg")
	if cat == "tree":
		for p in A.model(name + "_lod").parts:
			if p.mesh.get_surface_count() > 0:
				make_multi(c.groups.tree_lod, p.mesh, list, false)

func apply_lod(c):
	var d = c.dist
	var g = c.groups
	g.veg.visible = d < veg_dist
	g.tree.visible = d < tree_dist
	g.tree_lod.visible = d >= tree_dist
	g.small.visible = d < tree_dist + 60.0
	if d < veg_dist and c.get("density", -1.0) != density:
		c["density"] = density
		for m in g.veg.get_children():
			m.multimesh.visible_instance_count = int(m.multimesh.instance_count * density)
	if d < 40.0 and c.body == null and c.node.visible:
		c.body = make_body(c)
	elif d > 90.0 and c.body != null:
		c.body.queue_free()
		c.body = null

func make_body(c) -> StaticBody:
	var body = StaticBody.new()
	c.node.add_child(body)
	for name in c.data.inst:
		var col = A.model(name).col
		if col.empty():
			continue
		var list = c.data.inst[name]
		for b in col:
			var shape = BoxShape.new()
			shape.extents = Vector3(b[3], b[4], b[5]) * 0.5
			for k in range(0, list.size(), 5):
				var s = CollisionShape.new()
				s.shape = shape
				var basis = Basis(Vector3.UP, list[k + 3])
				s.transform = Transform(basis, Vector3(list[k], list[k + 1], list[k + 2]) + basis.xform(Vector3(b[0], b[1], b[2]) * list[k + 4]))
				body.add_child(s)
	return body

func loading() -> bool:
	return not queue.empty()
