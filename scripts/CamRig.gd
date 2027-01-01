extends Camera
# Камера зверху під кутом: обертання, зум, переміщення (ПК і сенсор)
var cfg            # Config.gd
var world
var target : Spatial
var exclude = []
var enabled = true
var yaw = 32.0
var pitch = 50.0
var follow_pause = 0.0   # після ручного повороту камера не перехоплює керування
var look = Vector3.ZERO  # зсув погляду вперед за напрямком руху
var dist = 22.0
var pan = Vector3.ZERO
var last = Vector3.ZERO
var focus = Vector3.ZERO
var cur = Vector3(32, 50, 22) # згладжені yaw, pitch, dist
var fingers = {}

func home():
	yaw = 32.0
	pitch = 50.0
	follow_pause = 0.0
	dist = 22.0
	pan = Vector3.ZERO

func jump():
	# миттєво поставити камеру на ціль (після телепортації)
	pan = Vector3.ZERO
	look = Vector3.ZERO
	if cfg.v.follow_cam and target.has_method("drive"):
		yaw = rad2deg(target.rotation.y)
	focus = target.translation + Vector3.UP
	last = target.translation
	cur = Vector3(yaw, pitch, dist)
	translation = focus + offset(cur.x, cur.y, cur.z)
	look_at(focus, Vector3.UP)

func offset(yw, pt, d) -> Vector3:
	var p = deg2rad(pt)
	var y = deg2rad(yw)
	return Vector3(sin(y) * cos(p), sin(p), cos(y) * cos(p)) * d

func rotate_view(d):
	var s = cfg.v.rot_sens * (-1.0 if cfg.v.invert else 1.0)
	follow_pause = 4.0
	yaw = wrapf(yaw - d.x * 0.3 * s, -180, 180)
	pitch = clamp(pitch + d.y * 0.2 * cfg.v.rot_sens * (-1.0 if cfg.v.invert_y else 1.0), 45, 55)

func zoom(f):
	dist = clamp(dist * f, cfg.v.min_dist, cfg.v.max_dist)

func move_view(d):
	pan -= Basis(Vector3.UP, deg2rad(yaw)).xform(Vector3(d.x, 0, d.y)) * dist * 0.0015 * cfg.v.pan_speed
	if pan.length() > 220.0:
		pan = pan.normalized() * 220.0

func _unhandled_input(e):
	if not enabled:
		return
	if e is InputEventMouseButton and e.pressed:
		if e.button_index == BUTTON_WHEEL_UP:
			zoom(1.0 - 0.1 * cfg.v.zoom_speed)
		elif e.button_index == BUTTON_WHEEL_DOWN:
			zoom(1.0 + 0.1 * cfg.v.zoom_speed)
	elif e is InputEventMagnifyGesture:
		zoom(1.0 / e.factor)
	elif e is InputEventMouseMotion:
		if e.button_mask & BUTTON_MASK_RIGHT:
			rotate_view(e.relative)
		elif e.button_mask & BUTTON_MASK_MIDDLE:
			move_view(e.relative)
	elif OS.has_touchscreen_ui_hint():
		touch(e)

func touch(e):
	if e is InputEventScreenTouch:
		if e.pressed:
			fingers[e.index] = e.position
		else:
			fingers.erase(e.index)
	elif e is InputEventScreenDrag and fingers.has(e.index):
		var old = fingers[e.index]
		fingers[e.index] = e.position
		if fingers.size() == 1:
			rotate_view(e.relative)
			return
		for i in fingers:
			if i != e.index:
				var a = old.distance_to(fingers[i])
				var b = e.position.distance_to(fingers[i])
				if a > 10 and b > 10:
					zoom(pow(a / b, cfg.v.zoom_speed))
				move_view(e.relative * 0.5)
				return

func release(index):
	fingers.erase(index)

func _process(delta):
	if not enabled:
		fingers.clear()
	delta = min(delta, 0.1)
	if enabled:
		var k = Vector2(Input.get_action_strength("cam_right") - Input.get_action_strength("cam_left"), Input.get_action_strength("cam_down") - Input.get_action_strength("cam_up"))
		if k != Vector2.ZERO:
			move_view(-k * delta * 600.0)
		var r = Input.get_action_strength("cam_rot_right") - Input.get_action_strength("cam_rot_left")
		if r != 0.0:
			follow_pause = 4.0
			yaw = wrapf(yaw + r * delta * 90.0 * cfg.v.rot_sens, -180, 180)
	var t = target.translation
	if t.distance_to(last) > 0.02:
		pan = pan.linear_interpolate(Vector3.ZERO, min(1.0, 3.0 * delta))
	last = t
	var ahead = Vector3.ZERO
	follow_pause = max(0.0, follow_pause - delta)
	if cfg.v.follow_cam and target.has_method("drive"):
		ahead = -target.transform.basis.z * clamp(target.speed * 0.6, -3.0, 6.0)
		# повертаємось за трактором лише під час руху, щоб на стоянці нічого не тремтіло
		if follow_pause <= 0.0 and abs(target.speed) > 0.5:
			yaw = wrapf(rad2deg(lerp_angle(deg2rad(yaw), target.rotation.y, min(1.0, 2.0 * delta))), -180, 180)
	look = look.linear_interpolate(ahead, min(1.0, 2.0 * delta))
	var f = t + pan + look
	var w = min(1.0, cfg.v.smooth * delta)
	focus = focus.linear_interpolate(f + Vector3.UP, min(1.0, cfg.v.smooth * 1.4 * delta))
	cur.x = rad2deg(lerp_angle(deg2rad(cur.x), deg2rad(yaw), w))
	cur.y = lerp(cur.y, pitch, w)
	cur.z = lerp(cur.z, clamp(dist, cfg.v.min_dist, cfg.v.max_dist), w)
	# якщо щось затуляє огляд, спершу піднімаємо камеру, потім наближаємо
	var space = get_world().direct_space_state
	var pos
	var hit = {}
	for up in [0, 12, 24]:
		pos = focus + offset(cur.x, min(cur.y + up, 80), cur.z)
		hit = space.intersect_ray(focus, pos, exclude, 1)  # авто не смикають камеру
		if hit.empty() or cur.z > 45.0:
			hit = {}
			break
	if not hit.empty():
		pos = hit.position.linear_interpolate(focus, 0.1)
	pos.y = max(pos.y, world.ground(pos.x, pos.z) + 1.5)
	translation = translation.linear_interpolate(pos, min(1.0, 16.0 * delta))
	if translation.distance_to(focus) > 0.5:
		look_at(focus, Vector3.UP)
