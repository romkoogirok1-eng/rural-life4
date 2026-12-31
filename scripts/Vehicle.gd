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

func setup(item_id, item_spec, w):
	id = item_id
	spec = item_spec
	world = w

func _ready():
	collision_layer = 1
	add_child(visual)
	var model = A.spawn(id, visual)
	var m = A.model(id)
	for n in model.get_children():
		if n.name.begins_with("wheel_"):
			var r = n.translation.y
			wheels.append({"node": n, "r": max(r, 0.3), "front": n.name.begins_with("wheel_f"), "spin": 0.0})
			hitch_local.z = max(hitch_local.z, n.translation.z + r + 0.3)
	var size = m.hi - m.lo
	var box = BoxShape.new()
	box.extents = Vector3(min(size.x, 3.0) * 0.45, 0.9, size.z * 0.45)
	var c = CollisionShape.new()
	c.shape = box
	c.translation = Vector3(0, 1.35, (m.lo.z + m.hi.z) * 0.5)
	add_child(c)
	snap()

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
	rotation.y += yaw_rate * delta
	blocked = false
	var fwd = -transform.basis.z
	var nose = translation + fwd * (1.8 if speed >= 0 else -1.8)
	if abs(speed) > 0.01 and not world.passable(nose.x, nose.z):
		speed = 0.0
		blocked = true
		rotation.y = old_yaw
	if abs(speed) > 0.01:
		var res = move_and_slide(fwd * speed, Vector3.UP)
		if get_slide_count() > 0:
			speed = clamp(res.dot(fwd), -abs(speed), abs(speed))
	update_rpm(gas, brake, delta)
	snap()
	for w in wheels:
		w.spin = wrapf(w.spin - speed * delta / w.r, -PI, PI)
		var b = Basis(Vector3.RIGHT, w.spin)
		var st = -steer * max_angle if w.front else 0.0
		if spec.get("rear_steer", false):
			st = 0.0 if w.front else steer * max_angle
		w.node.transform.basis = Basis(Vector3.UP, st) * b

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
