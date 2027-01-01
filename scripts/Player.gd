extends KinematicBody
# Фермер, що ходить пішки
const A = preload("res://scripts/Assets.gd")
var world
var model
var limbs = []
var phase = 0.0
var shape
var vel = Vector3.ZERO

func _ready():
	collision_layer = 1 | 2
	collision_mask = 1 | 4
	var c = CollisionShape.new()
	var s = CapsuleShape.new()
	s.radius = 0.35
	s.height = 1.0
	c.shape = s
	c.rotation_degrees.x = 90
	c.translation.y = 0.9
	add_child(c)
	shape = c
	model = A.spawn("person", self)
	for n in ["leg_l", "leg_r", "arm_l", "arm_r"]:
		limbs.append(model.get_node(n))

func forward() -> Vector3:
	return -model.global_transform.basis.z

func move(dir: Vector3, delta: float):
	var walking = dir.length() > 0.1
	var v = dir * 5.0
	var next = translation + dir.normalized() * 0.5
	if walking and not world.passable(next.x, next.z):
		v = Vector3.ZERO
	vel = move_and_slide(v, Vector3.UP)
	translation.y = world.height(translation.x, translation.z)
	if walking:
		model.rotation.y = lerp_angle(model.rotation.y, atan2(-dir.x, -dir.z), min(1.0, 14.0 * delta))
		phase += delta * 9.0 * dir.length()
	var a = sin(phase) * 0.65 if walking else 0.0
	for i in 4:
		var target = a if i == 0 or i == 3 else -a
		limbs[i].rotation.x = lerp(limbs[i].rotation.x, target, min(1.0, 18.0 * delta))
