extends KinematicBody
# Трактор або комбайн: фізика руху, оберти двигуна, колеса, нахил по рельєфу
const A = preload("res://scripts/Assets.gd")
var id = "tractor_start"
var spec : Dictionary
var world
var speed = 0.0
var rpm = 0.0
var throttle = 0.0
var steer = 0.0
var engine_on = false
var blocked = false
var visual = Spatial.new()
var wheels = []
var implement = null
var hitch_local = Vector3(0, 0, 2.0)
var boxes = []           # CollisionShape корпусу (у комбайна ще й жатки)
var half_width = 1.2     # половина ширини корпусу
var front = -2.0         # межі корпусу по осі Z (перед — від'ємний)
var rear = 2.0

func setup(item_id, item_spec, w):
	id = item_id
	spec = item_spec
	world = w

func _ready():
	collision_layer = 1 | 2     # 2 — "перешкода для автомобілів"
	collision_mask = 1 | 4      # 4 — автомобілі
	add_child(visual)
	var model = A.spawn(id, visual)
	var m = A.model(id)
	for n in model.get_children():
		if n.name.begins_with("wheel_"):
			var r = n.translation.y
			wheels.append({"node": n, "r": max(r, 0.3), "front": n.name.begins_with("wheel_f"), "spin": 0.0})
			hitch_local.z = max(hitch_local.z, n.translation.z + r + 0.3)
	var size = m.hi - m.lo
	# коробка корпусу з даних моделі
	var center = Vector3(0, 1.35, (m.lo.z + m.hi.z) * 0.5)
	var full = Vector3(min(size.x, 3.0) * 0.9, 1.8, size.z * 0.9)
	if not m.col.empty():
		var b = m.col[0]
		center = Vector3(b[0], b[1], b[2])
		full = Vector3(b[3], b[4], b[5])
	add_box(center, full)
	half_width = full.x * 0.5
	front = center.z - full.z * 0.5
	rear = center.z + full.z * 0.5
	# широка жатка комбайна попереду корпусу
	if size.x > full.x + 0.8 and m.lo.z < front - 0.3:
		add_box(Vector3(0, 0.9, (m.lo.z + front) * 0.5), Vector3(size.x, 1.0, front - m.lo.z))
	snap()

func add_box(center: Vector3, full: Vector3):
	var box = BoxShape.new()
	box.extents = full * 0.5
	var c = CollisionShape.new()
	c.shape = box
	c.translation = center
	add_child(c)
	boxes.append(c)

# горизонтальна відстань від точки до корпусу
func distance_to_body(p: Vector3) -> float:
	var local = to_local(p)
	var dx = max(abs(local.x) - half_width, 0.0)
	var dz = max(max(front - local.z, local.z - rear), 0.0)
	return Vector2(dx, dz).length()

# з ким зараз перетинається корпус
func touching() -> Array:
	var out = []
	var space = get_world().direct_space_state
	var skip = [get_rid()]
	if implement:
		skip.append(implement.get_rid())
	for c in boxes:
		var q = PhysicsShapeQueryParameters.new()
		q.set_shape(c.shape)
		q.transform = global_transform * c.transform
		q.exclude = skip
		q.collision_mask = collision_mask
		for hit in space.intersect_shape(q, 32):
			out.append("%d:%d" % [hit.collider_id, hit.shape])
	return out

func start_engine():
	engine_on = true
	rpm = 800.0

func stop_engine():
	engine_on = false
	throttle = 0.0

func drive(gas: float, brake: float, turn: float, delta: float):
	var top = spec.get("speed", 30.0) / 3.6
	var acc = spec.get("accel", 3.0)
	var surf = world.surface(translation.x, translation.z)
	var grip = [0.82, 1.0, 0.95, 0.9, 0.7][surf]
	if gas > 0.05 and engine_on:
		if speed < -0.3:
			speed = move_toward(speed, 0.0, 10.0 * delta)
		else:
			speed = move_toward(speed, top * grip * gas, acc * (1.0 - 0.5 * clamp(speed / top, 0.0, 1.0)) * delta)
	elif brake > 0.05 and engine_on:
		if speed > 0.3:
			speed = move_toward(speed, 0.0, 11.0 * delta)
		else:
			speed = move_toward(speed, -min(top * 0.35, 3.5), acc * delta)
	else:
		speed = move_toward(speed, 0.0, (2.2 if engine_on else 4.0) * delta)
	steer = move_toward(steer, turn, 3.5 * delta)
	var wb = spec.get("wheelbase", 2.6)
	var max_angle = lerp(0.62, 0.3, clamp(abs(speed) / 12.0, 0.0, 1.0))
	var yaw_rate = -speed / wb * tan(steer * max_angle)
	if spec.get("rear_steer", false):
		yaw_rate *= 1.0
	var old_yaw = rotation.y
	blocked = false
	if abs(yaw_rate) > 0.001:
		var before = touching()
		rotation.y += yaw_rate * delta
		# поворот не повинен заганяти корпус у стіну, дерево чи іншу машину
		for key in touching():
			if not key in before:
				rotation.y = old_yaw
				blocked = true
				break
	var fwd = -transform.basis.z
	var start_pos = translation
	var nose = translation + fwd * (1.8 if speed >= 0 else -1.8)
	if abs(speed) > 0.01 and not world.passable(nose.x, nose.z):
		speed = 0.0
		blocked = true
		rotation.y = old_yaw
	if abs(speed) > 0.01:
		var res = move_and_slide(fwd * speed, Vector3.UP)
		var only_light = push_objects(delta)
		if only_light:
			speed *= 0.97     # штовхаємо тюк: трохи гальмуємо, але не зупиняємось
		elif get_slide_count() > 0:
			speed = clamp(res.dot(fwd), -abs(speed), abs(speed))
	update_rpm(gas, brake, delta)
	snap()
	animate_wheels((translation - start_pos).dot(fwd), delta, max_angle, wb)

# обертання за реально пройденим шляхом і поворот керованої осі (геометрія Аккермана)
func animate_wheels(moved: float, _delta: float, max_angle: float, wb: float):
	var rear_steer = spec.get("rear_steer", false)
	var angle = -steer * max_angle
	for w in wheels:
		# крок обмежено, щоб протектор на швидкості не "крутився назад" для ока
		w.spin = wrapf(w.spin - clamp(moved / w.r, -0.16, 0.16), -PI, PI)
		var st = 0.0
		if w.front != rear_steer and abs(angle) > 0.001:
			var radius = wb / tan(angle)
			st = atan(wb / (radius + w.node.translation.x))
			if rear_steer:
				st = -st
		w.node.transform.basis = Basis(Vector3.UP, st) * Basis(Vector3.RIGHT, w.spin)

# тюки та інші легкі предмети техніка відсуває, а не впирається в них назавжди
# повертає true, якщо впиралися тільки в предмети, які вдалося зрушити
func push_objects(delta: float) -> bool:
	var pushed = []
	var only_light = get_slide_count() > 0
	for i in get_slide_count():
		var hit = get_slide_collision(i)
		var o = hit.collider
		if o == null or not o.is_in_group("pushable"):
			only_light = false
			continue
		if o in pushed:
			continue
		pushed.append(o)
		var dir = -hit.normal
		dir.y = 0
		var step = dir.normalized() * abs(speed) * delta
		var to = o.translation + step
		if world.passable(to.x, to.z):
			if o.move_and_collide(step) != null:
				only_light = false
			o.translation.y = world.height(o.translation.x, o.translation.z)
		else:
			only_light = false
	return only_light

func update_rpm(gas, brake, delta):
	if not engine_on:
		rpm = move_toward(rpm, 0.0, 900.0 * delta)
		throttle = 0.0
		return
	throttle = max(gas, brake * (1.0 if speed < 0.2 else 0.0))
	var top = spec.get("speed", 30.0) / 3.6
	var s = clamp(abs(speed) / top, 0.0, 1.0)
	# чотири "передачі": оберти ростуть і спадають під час перемикань
	var gear = min(3, int(s * 4.0))
	var in_gear = s * 4.0 - gear
	var target = 800.0 + throttle * 650.0 + (in_gear * 700.0 + gear * 110.0 if s > 0.02 else 0.0)
	if gas > 0.05 and s < 0.05:
		target = 1500.0
	rpm = lerp(rpm, clamp(target, 800.0, 2300.0), min(1.0, 4.0 * delta))

func snap():
	var p = translation
	var fwd = -transform.basis.z
	var right = transform.basis.x
	var y = world.height(p.x, p.z)
	translation.y = y
	var f = world.height(p.x + fwd.x * 1.4, p.z + fwd.z * 1.4)
	var b = world.height(p.x - fwd.x * 1.4, p.z - fwd.z * 1.4)
	var l = world.height(p.x - right.x, p.z - right.z)
	var r = world.height(p.x + right.x, p.z + right.z)
	var pitch = atan2(f - b, 2.8)
	var roll = atan2(r - l, 2.0)
	visual.rotation = Vector3(clamp(pitch, -0.3, 0.3), 0, clamp(roll, -0.3, 0.3))

func hitch_point() -> Vector3:
	return transform.xform(hitch_local)
