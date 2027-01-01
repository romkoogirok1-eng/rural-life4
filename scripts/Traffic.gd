extends Spatial
# Автомобілі на дорогах: праворуч, повороти на перехрестях, уникнення зіткнень
const A = preload("res://scripts/Assets.gd")
const MODELS = ["car_sedan", "car_hatch", "car_wagon", "car_pickup", "car_van", "car_old", "car_sedan", "car_hatch", "car_truck", "car_grain", "car_bus"]
var world
var obstacles = []     # гравець і техніка
var cars = []
var nodes
var edges = []
var links = []         # для кожного вузла: [ребро, чи з початку]
var locks = {}
var count = 14
var rng = RandomNumberGenerator.new()
var engine_stream
var spawn_wait = 0.0
var held_by_player = false   # попереду гравець або техніка: крізь них не їдемо

func _ready():
	rng.randomize()
	nodes = world.info.nodes
	for i in nodes.size():
		links.append([])
	for e in world.info.edges:
		var i = edges.size()
		var length = [0.0]
		for k in range(1, e.p.size()):
			length.append(length[k - 1] + e.p[k].distance_to(e.p[k - 1]))
		edges.append({"a": int(e.a), "b": int(e.b), "type": e.type, "p": e.p, "len": length[-1]})
		links[int(e.a)].append([i, true])
		links[int(e.b)].append([i, false])
	engine_stream = load("res://assets/audio/car_loop.wav").duplicate()
	engine_stream.loop_mode = AudioStreamSample.LOOP_FORWARD
	engine_stream.loop_end = int(engine_stream.get_length() * engine_stream.mix_rate) - 1

func lane(ei: int, forward: bool) -> PoolVector3Array:
	var e = edges[ei]
	var pts = e.p
	var n = pts.size()
	var off = 1.75 if e.type == "asphalt" else 1.25
	var out = PoolVector3Array()
	for k in n:
		var i = k if forward else n - 1 - k
		var a = pts[max(i - 1, 0)]
		var b = pts[min(i + 1, n - 1)]
		var d = (b - a) if forward else (a - b)
		d.y = 0
		var right = d.normalized().cross(Vector3.UP)
		out.append(pts[i] + right * off)
	return out

func trimmed(path: PoolVector3Array, cut: float) -> PoolVector3Array:
	var out = PoolVector3Array()
	var first = path[0]
	var last = path[path.size() - 1]
	for p in path:
		if p.distance_to(first) > cut and p.distance_to(last) > cut:
			out.append(p)
	if out.empty():
		out.append(path[path.size() / 2])
	return out

func choose(node: int, from_edge: int) -> Array:
	var opts = []
	for l in links[node]:
		if l[0] != from_edge:
			opts.append(l)
	if opts.empty():
		return links[node][0]
	return opts[rng.randi() % opts.size()]

func extend(c):
	var node = edges[c.edge].b if c.fwd else edges[c.edge].a
	var nxt = choose(node, c.edge)
	var path = trimmed(lane(nxt[0], nxt[1]), 9.0)
	var p0 = c.path[c.path.size() - 1]
	var p2 = path[0]
	var center = nodes[node]
	var p1 = Vector3(center.x, (p0.y + p2.y) * 0.5, center.y)
	# контрольна точка — перетин напрямків смуг, щоб поворот ішов своєю смугою
	var d0 = p0 - c.path[max(c.path.size() - 2, 0)]
	var d2 = path[min(1, path.size() - 1)] - p2
	var hit = Geometry.line_intersects_line_2d(Vector2(p0.x, p0.z), Vector2(d0.x, d0.z), Vector2(p2.x, p2.z), Vector2(d2.x, d2.z))
	if hit != null and hit.distance_to(center) < 8.0:
		p1.x = hit.x
		p1.z = hit.y
	var start_index = c.path.size()
	for i in range(1, 8):
		var t = i / 8.0
		c.path.append(p0.linear_interpolate(p1, t).linear_interpolate(p1.linear_interpolate(p2, t), t))
	for p in path:
		c.path.append(p)
	c.turns.append({"node": node, "from": start_index - 1, "to": start_index + 7})
	c.edge = nxt[0]
	c.fwd = nxt[1]
	c.limits.append([start_index, speed_of(nxt[0], c.truck)])

func speed_of(ei, truck) -> float:
	var v = 17.0 if edges[ei].type == "asphalt" else 9.5
	return v * (0.75 if truck else 1.0)

func spawn(focus: Vector3, near: float) -> bool:
	for attempt in 12:
		var ei = rng.randi() % edges.size()
		var fwd = rng.randf() < 0.5
		var path = Array(trimmed(lane(ei, fwd), 9.0))
		var i = rng.randi() % path.size()
		var p = path[i]
		var d = Vector2(p.x - focus.x, p.z - focus.z).length()
		if d < near or d > 330.0:
			continue
		var free = true
		for o in cars:
			if o.node.translation.distance_to(p) < 14.0:
				free = false
		if not free:
			continue
		var name = MODELS[rng.randi() % MODELS.size()]
		var node = A.spawn(name, self)
		# фізичне тіло авто: гравець і техніка не проходять крізь нього
		var body = KinematicBody.new()
		body.collision_layer = 4
		body.collision_mask = 2
		A.add_colliders(body, name)
		node.add_child(body)
		var wheels = []
		for n in node.get_children():
			if n.name.begins_with("wheel_"):
				wheels.append(n)
		var truck = name in ["car_truck", "car_grain", "car_bus"]
		var snd = AudioStreamPlayer3D.new()
		snd.stream = engine_stream
		snd.bus = "Effects"
		snd.unit_size = 5.0
		snd.max_distance = 70.0
		snd.pitch_scale = 0.75 if truck else 1.0
		node.add_child(snd)
		snd.play(rng.randf() * 1.0)
		var c = {"body": body, "node": node, "path": path, "i": i, "t": 0.0, "v": 0.0, "edge": ei, "fwd": fwd, "truck": truck, "wheels": wheels, "snd": snd,
			"base": snd.pitch_scale, "limits": [[0, speed_of(ei, truck)]], "turns": [], "mood": rng.randf_range(0.82, 1.12), "len": 3.6 if truck else 2.4, "stuck": 0.0, "spin": 0.0}
		c.v = speed_of(ei, truck) * c.mood
		cars.append(c)
		place(c)
		return true
	return false

func remove(c):
	for k in locks.keys():
		if locks[k] == c.node:
			locks.erase(k)
	c.node.queue_free()
	cars.erase(c)

func place(c):
	var a = c.path[c.i]
	var b = c.path[min(c.i + 1, c.path.size() - 1)]
	var p = a.linear_interpolate(b, c.t)
	var d = b - a
	c.node.translation = p
	if Vector2(d.x, d.z).length() > 0.05:
		var yaw = atan2(-d.x, -d.z)
		var cur = c.node.rotation.y
		c.node.rotation = Vector3(atan2(d.y, Vector2(d.x, d.z).length()), lerp_angle(cur, yaw, 0.35) if c.v > 0.1 else cur, 0)

func clear_ahead(c, fwd: Vector3) -> float:
	# відстань до найближчої перешкоди попереду
	var best = 1000.0
	held_by_player = false
	var p = c.node.translation
	for o in cars:
		if o == c:
			continue
		var rel = o.node.translation - p
		var along = rel.dot(fwd)
		if along > 0 and along < 30.0 and abs(rel.x * fwd.z - rel.z * fwd.x) < 1.9:
			# зустрічні на сусідній смузі не заважають
			best = min(best, along - c.len - o.len)
	for o in obstacles:
		if not is_instance_valid(o) or not o.visible:
			continue
		var rel = o.translation - p
		var along = rel.dot(fwd)
		if along > 0 and along < 30.0 and abs(rel.x * fwd.z - rel.z * fwd.x) < 2.6:
			best = min(best, along - c.len - 2.0)
			if along < c.len + 6.0:
				held_by_player = true
	return best

# чи зачепить авто гравця або техніку, проїхавши ще dist метрів
func would_hit(c, fwd: Vector3, dist: float) -> bool:
	var p = c.node.translation
	for o in obstacles:
		if is_instance_valid(o) and o.visible and o.translation.distance_squared_to(p) < 100.0:
			return c.body.test_move(c.body.global_transform, fwd * (dist + 0.1))
	return false

func update(delta: float, focus: Vector3):
	for c in cars.duplicate():
		if Vector2(c.node.translation.x - focus.x, c.node.translation.z - focus.z).length() > 380.0:
			remove(c)
	while cars.size() > count:
		remove(cars[-1])
	# якщо вільного місця нема, не шукаємо його щокадру
	spawn_wait -= delta
	if cars.size() < count and spawn_wait <= 0.0:
		if not spawn(focus, 110.0):
			spawn_wait = 0.5
	for c in cars:
		while c.path.size() - c.i < 14:
			extend(c)
		var fwd = c.path[c.i + 1] - c.path[c.i]
		fwd.y = 0
		fwd = fwd.normalized()
		while c.limits.size() > 1 and c.i >= c.limits[1][0]:
			c.limits.pop_front()
		var target = c.limits[0][1] * c.mood
		# поворот: пригальмувати та зайняти перехрестя
		if not c.turns.empty():
			var turn = c.turns[0]
			var to_turn = 0.0
			if c.i < turn.from:
				to_turn = c.node.translation.distance_to(c.path[turn.from])
			if to_turn < 18.0:
				target = min(target, 6.5)
				var node = turn.node
				if links[node].size() > 2:
					if not locks.has(node) or not is_instance_valid(locks[node]):
						locks[node] = c.node
					if locks[node] != c.node and c.stuck < 8.0:
						target = 0.0 if to_turn < 4.0 else min(target, to_turn * 0.4)
			if c.i >= turn.to + 2:
				if locks.get(turn.node) == c.node:
					locks.erase(turn.node)
				c.turns.pop_front()
		var gap = clear_ahead(c, fwd)
		if gap < 4.0 + c.v * 1.1:
			target = min(target, max(0.0, gap - 2.5) * 0.9)
		if c.stuck > 14.0 and not held_by_player:
			target = max(target, 3.0)
		c.stuck = c.stuck + delta if c.v < 0.4 else max(0.0, c.stuck - delta * 2.0)
		c.v = move_toward(c.v, target, (9.0 if target < c.v else 3.0) * delta)
		var move = c.v * delta
		if move > 0.0 and would_hit(c, fwd, move):
			c.v = 0.0
			move = 0.0
		while move > 0 and c.i < c.path.size() - 2:
			var seg = c.path[c.i].distance_to(c.path[c.i + 1])
			var left = seg * (1.0 - c.t)
			if move < left:
				c.t += move / seg
				break
			move -= left
			c.i += 1
			c.t = 0.0
		if c.i > 60:
			for k in range(40):
				c.path.remove(0)
			c.i -= 40
			for t in c.turns:
				t.from -= 40
				t.to -= 40
			for l in c.limits:
				l[0] -= 40
		place(c)
		c.spin = wrapf(c.spin - c.v * delta / 0.4, -PI, PI)
		for w in c.wheels:
			w.transform.basis = Basis(Vector3.RIGHT, c.spin)
		c.snd.pitch_scale = c.base * (0.8 + c.v / 25.0)
