extends KinematicBody
# Причіпне знаряддя: точка зчіпки в (0,0,0), корпус тягнеться вздовж +Z
const A = preload("res://scripts/Assets.gd")
var id = ""
var world
var tractor = null
var axle = Vector3.ZERO
var length = 2.0
var visual = Spatial.new()
var wheels = []
var shape : CollisionShape

func setup(item_id, w):
	id = item_id
	world = w

func _ready():
	collision_layer = 1 | 2
	collision_mask = 1 | 4
	add_child(visual)
	var model = A.spawn(id, visual)
	var m = A.model(id)
	var z = 0.0
	for n in model.get_children():
		if n.name.begins_with("wheel_"):
			wheels.append({"node": n, "r": max(n.translation.y, 0.2), "spin": 0.0})
			z += n.translation.z
	length = z / wheels.size() if wheels.size() else (m.hi.z * 0.6)
	var box = BoxShape.new()
	var size = m.hi - m.lo
	box.extents = Vector3(min(size.x, 3.6) * 0.42, 0.55, max(0.4, size.z - 1.0) * 0.42)
	shape = CollisionShape.new()
	shape.shape = box
	shape.translation = Vector3(0, 0.9, (m.lo.z + m.hi.z) * 0.5 + 0.35)
	add_child(shape)
	reset_axle()
	snap()

func reset_axle():
	axle = transform.xform(Vector3(0, 0, length))

func attach(t):
	tractor = t
	t.implement = self
	t.add_collision_exception_with(self)
	shape.disabled = true
	var h = t.hitch_point()
	rotation.y = t.rotation.y
	translation = h
	reset_axle()
	snap()

func detach():
	if tractor:
		tractor.implement = null
		# після відчеплення трактор знову не може проїхати крізь знаряддя
		tractor.remove_collision_exception_with(self)
	tractor = null
	shape.disabled = false

func follow(delta):
	if tractor == null:
		return
	var h = tractor.hitch_point()
	var moved = Vector2(h.x - translation.x, h.z - translation.z).length()
	var d = Vector3(h.x - axle.x, 0, h.z - axle.z)
	if d.length() < 0.01:
		d = -tractor.transform.basis.z
	d = d.normalized()
	axle = Vector3(h.x - d.x * length, 0, h.z - d.z * length)
	translation = h
	rotation.y = atan2(-d.x, -d.z)
	snap()
	var sgn = 1.0 if tractor.speed >= 0 else -1.0
	for w in wheels:
		w.spin = wrapf(w.spin - moved * sgn / w.r, -PI, PI)
		w.node.transform.basis = Basis(Vector3.RIGHT, w.spin)

func snap():
	var y = world.height(translation.x, translation.z)
	translation.y = y
	var back = transform.xform(Vector3(0, 0, length))
	visual.rotation.x = clamp(atan2(y - world.height(back.x, back.z), max(length, 0.5)), -0.3, 0.3)
