extends Spatial
const A = preload("res://scripts/Assets.gd")
const UI = preload("res://scripts/UI.gd")
const Catalog = preload("res://scripts/Catalog.gd")
var cfg = preload("res://scripts/Config.gd").new()
var eco = preload("res://scripts/Economy.gd").new()
var world = preload("res://scripts/World.gd").new()
var player = preload("res://scripts/Player.gd").new()
var cam = preload("res://scripts/CamRig.gd").new()
var hud = preload("res://scripts/Hud.gd").new()
var menus = preload("res://scripts/Menus.gd").new()
var shop = preload("res://scripts/Shop.gd").new()
var settings = preload("res://scripts/Settings.gd").new()
var audio = preload("res://scripts/Audio.gd").new()
var traffic = preload("res://scripts/Traffic.gd").new()
const Vehicle = preload("res://scripts/Vehicle.gd")
const Implement = preload("res://scripts/Implement.gd")

var vehicles = []
var implements = []
var bales = []
var records = {}         # вузол -> запис у збереженні
var driving = null       # техніка, в якій сидить гравець
var last_vehicle = null
var carried = null
var env : Environment
var sun : DirectionalLight
var listener = Listener.new()
var sky_screen = ""      # "", pause, settings, shop, map, place
var ghost = null
var ghost_item = null
var ghost_pos = Vector3.ZERO
var ghost_rot = 0.0
var ghost_ok = false
var ghost_mouse = false
var save_timer = 20.0
var water = 0.0
var water_timer = 0.0

func _ready():
	get_tree().set_quit_on_go_back(false)
	get_tree().set_auto_accept_quit(false)
	cfg.load_file()
	eco.load_file()
	setup_sky()
	add_child(world)
	player.world = world
	add_child(player)
	player.translation = Vector3(0, 0, 3)
	spawn_start()
	cam.cfg = cfg
	cam.world = world
	cam.target = player
	add_child(cam)
	cam.current = true
	cam.near = 1.0        # точніший буфер глибини: дорога й розмітка не мерехтять і не пробиваються
	add_child(listener)
	listener.make_current()
	audio.cfg = cfg
	add_child(audio)
	traffic.world = world
	traffic.obstacles = [player] + vehicles + implements
	add_child(traffic)
	var layer = CanvasLayer.new()
	add_child(layer)
	var root = Control.new()
	UI.full(root)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = UI.theme()
	layer.add_child(root)
	hud.cfg = cfg
	hud.world = world
	hud.cam = cam
	root.add_child(hud)
	menus.world = world
	menus.hud = hud
	root.add_child(menus)
	shop.eco = eco
	root.add_child(shop)
	settings.cfg = cfg
	root.add_child(settings)
	hud.connect("action", self, "on_action")
	menus.connect("action", self, "on_menu")
	shop.connect("closed", self, "set_screen", [""])
	shop.connect("buy", self, "on_buy")
	settings.connect("closed", self, "set_screen", [""])
	settings.connect("changed", self, "apply_settings")
	settings.connect("reset_game", self, "reset_game")
	eco.connect("changed", self, "money_changed")
	restore()
	money_changed()
	apply_settings()
	world.load_now(player.translation, min(cfg.v.view_dist, 220.0))
	cam.jump()

func setup_sky():
	var sky = ProceduralSky.new()
	sky.sky_top_color = Color(0.30, 0.52, 0.86)
	sky.sky_horizon_color = Color(0.74, 0.83, 0.93)
	sky.ground_horizon_color = Color(0.66, 0.72, 0.74)
	sky.ground_bottom_color = Color(0.25, 0.28, 0.22)
	sky.sun_latitude = 42
	sky.sun_longitude = -28
	sky.texture_size = Sky.RADIANCE_SIZE_128
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.70, 0.80, 0.92)
	env.ambient_light_color = Color(0.70, 0.79, 0.98)
	env.ambient_light_energy = 0.62
	env.fog_enabled = true
	env.fog_color = Color(0.70, 0.80, 0.92)
	env.fog_sun_color = Color(1.0, 0.90, 0.70)
	env.fog_sun_amount = 0.25
	env.fog_depth_enabled = true
	env.fog_depth_curve = 1.7
	var we = WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight.new()
	sun.rotation_degrees = Vector3(-43, -30, 0)
	sun.light_color = Color(1.0, 0.92, 0.77)
	sun.light_energy = 0.98
	sun.shadow_color = Color(0.06, 0.08, 0.16)
	sun.shadow_bias = 0.06
	add_child(sun)

# ---------- техніка та майно ----------
func add_vehicle(id, x, z, r):
	var v = Vehicle.new()
	v.setup(id, Catalog.item(id), world)
	v.translation = Vector3(x, 0, z)
	v.rotation.y = r
	add_child(v)
	vehicles.append(v)
	return v

func add_implement(id, x, z, r):
	var i = Implement.new()
	i.setup(id, world)
	i.translation = Vector3(x, 0, z)
	i.rotation.y = r
	add_child(i)
	implements.append(i)
	return i

func add_building(id, x, z, r):
	var n = A.spawn(id, self)
	n.translation = Vector3(x, world.height(x, z), z)
	n.rotation.y = r
	var body = StaticBody.new()
	A.add_colliders(body, id)
	n.add_child(body)
	if n.has_node("sails"):
		world.sails.append(n.get_node("sails"))
	return n

func spawn_owned(rec):
	var it = Catalog.item(rec.id)
	if it == null:
		return null
	var node
	match Catalog.kind(it):
		"vehicle":
			node = add_vehicle(rec.id, rec.x, rec.z, rec.r)
		"implement":
			node = add_implement(rec.id, rec.x, rec.z, rec.r)
		_:
			node = add_building(rec.id, rec.x, rec.z, rec.r)
	records[node] = rec
	return node

func spawn_start():
	var v = add_vehicle("tractor_start", -5, 3, 0)
	last_vehicle = v
	for i in 8:
		var b = KinematicBody.new()
		b.add_to_group("pushable")
		b.collision_layer = 1 | 2
		b.collision_mask = 1 | 4
		var x = 12 + (i % 4) * 1.8
		var z = -5 + int(i / 4) * 1.8
		b.translation = Vector3(x, world.ground(x, z), z)
		A.spawn("hay_round", b)
		var s = CollisionShape.new()
		var box = BoxShape.new()
		box.extents = Vector3(0.65, 0.65, 0.65)
		s.shape = box
		s.translation.y = 0.65
		b.add_child(s)
		add_child(b)
		bales.append(b)

func restore():
	for rec in eco.owned:
		spawn_owned(rec)
	var st = eco.state
	if st.has("player"):
		player.translation = Vector3(st.player[0], 0, st.player[1])
	if st.has("tractor"):
		var v = vehicles[0]
		v.translation = Vector3(st.tractor[0], 0, st.tractor[1])
		v.rotation.y = st.tractor[2]
		v.snap()
	player.translation.y = world.height(player.translation.x, player.translation.z)
	traffic.obstacles = [player] + vehicles + implements

func save_game():
	for node in records:
		if node is Vehicle or node is Implement:
			records[node].x = node.translation.x
			records[node].z = node.translation.z
			records[node].r = node.rotation.y
	var p = driving.translation if driving else player.translation
	if driving:
		p += driving.transform.basis.x * 2.4
	var v = vehicles[0]
	eco.state = {"player": [p.x, p.z], "tractor": [v.translation.x, v.translation.z, v.rotation.y]}
	eco.save_file()

func reset_game():
	eco.reset()
	get_tree().reload_current_scene()

func money_changed():
	hud.set_money(eco.money)
	shop.refresh()

# вільне місце на майданчику ферми для нової техніки
func parking_spot() -> Vector2:
	for row in 4:
		for col in 5:
			var p = Vector2(-32 - col * 7.5, -14 + row * 8.5)
			var free = true
			for o in vehicles + implements:
				if Vector2(o.translation.x, o.translation.z).distance_to(p) < 5.5:
					free = false
			if free:
				return p
	return Vector2(-32 - rand_range(0, 30), 18 + rand_range(0, 4))

func on_buy(item):
	if not eco.can_buy(item):
		audio.play("ui_error")
		shop.say("Недостатньо коштів")
		return
	if Catalog.kind(item) == "building":
		start_placement(item)
		return
	var p = parking_spot()
	var index = eco.buy(item, p.x, p.y, 0.0)
	if index < 0:
		return
	spawn_owned(eco.owned[index])
	traffic.obstacles = [player] + vehicles + implements
	audio.play("ui_buy")
	shop.say("Придбано: %s — чекає на майданчику біля вашої ферми" % item.name)

# ---------- розміщення будівель ----------
func start_placement(item):
	ghost_item = item
	shop.close()
	set_screen("place")
	ghost = A.spawn(item.id, self)
	var f = cam.focus
	var fwd = -cam.global_transform.basis.z
	fwd.y = 0
	var size = A.model(item.id)
	var reach = max(size.hi.x - size.lo.x, size.hi.z - size.lo.z) * 0.75
	ghost_pos = f + fwd.normalized() * (reach + 3.0)
	ghost_rot = round(deg2rad(cam.yaw) / (PI / 8)) * PI / 8
	ghost_mouse = false
	update_ghost()

func ghost_material(ok):
	var m = SpatialMaterial.new()
	m.flags_transparent = true
	m.flags_unshaded = true
	m.albedo_color = Color(0.3, 1.0, 0.4, 0.55) if ok else Color(1.0, 0.25, 0.2, 0.55)
	return m

func check_place() -> String:
	var m = A.model(ghost_item.id)
	var basis = Basis(Vector3.UP, ghost_rot)
	var lo = m.lo
	var hi = m.hi
	var hmin = 100.0
	var hmax = -100.0
	for i in 5:
		for j in 5:
			var p = ghost_pos + basis.xform(Vector3(lerp(lo.x, hi.x, i / 4.0), 0, lerp(lo.z, hi.z, j / 4.0)))
			if not world.passable(p.x, p.z) or world.ground(p.x, p.z) < -0.4:
				return "Тут вода або край карти"
			var s = world.surface(p.x, p.z)
			if s >= 1 and s <= 3:
				return "Не можна будувати на дорозі"
			var h = world.ground(p.x, p.z)
			hmin = min(hmin, h)
			hmax = max(hmax, h)
	if hmax - hmin > 0.9:
		return "Занадто крутий схил"
	world.ensure_bodies(ghost_pos, max(hi.x - lo.x, hi.z - lo.z) + 5.0)
	var q = PhysicsShapeQueryParameters.new()
	var box = BoxShape.new()
	box.extents = Vector3((hi.x - lo.x) * 0.5, 1.5, (hi.z - lo.z) * 0.5)
	q.set_shape(box)
	q.transform = Transform(basis, ghost_pos + Vector3(0, hmax + 1.6, 0) - Vector3(0, ghost_pos.y, 0) + basis.xform(Vector3((lo.x + hi.x) / 2, 0, (lo.z + hi.z) / 2)))
	if not get_world().direct_space_state.intersect_shape(q, 1).empty():
		return "Місце зайняте"
	return ""

func update_ghost():
	ghost_pos.y = world.height(ghost_pos.x, ghost_pos.z)
	ghost.translation = ghost_pos
	ghost.rotation.y = ghost_rot
	var why = check_place()
	ghost_ok = why == ""
	var mat = ghost_material(ghost_ok)
	for c in ghost.get_children():
		c.material_override = mat
		c.cast_shadow = GeometryInstance.SHADOW_CASTING_SETTING_OFF
	menus.place_label.text = why if why != "" else "%s — %s. Торкніться землі, щоб перемістити" % [ghost_item.name, eco.format(ghost_item.price)]

func confirm_placement():
	if not ghost:
		return
	update_ghost()
	if not ghost_ok:
		audio.play("ui_error")
		return
	var index = eco.buy(ghost_item, ghost_pos.x, ghost_pos.z, ghost_rot)
	if index < 0:
		audio.play("ui_error")
		return
	spawn_owned(eco.owned[index])
	audio.play("ui_buy")
	hud.say("Збудовано: " + ghost_item.name)
	end_placement()

func end_placement():
	if ghost:
		ghost.queue_free()
		ghost = null
	set_screen("")

func ground_under(screen_pos) -> Vector3:
	var o = cam.project_ray_origin(screen_pos)
	var d = cam.project_ray_normal(screen_pos)
	var t = 0.0
	while t < 400.0:
		var p = o + d * t
		if p.y <= world.height(p.x, p.z):
			return p
		t += 0.6
	return ghost_pos

# ---------- екрани ----------
func set_screen(s):
	sky_screen = s
	menus.pause.visible = s == "pause"
	menus.map.visible = s == "map"
	menus.place_bar.visible = s == "place"
	shop.visible = s == "shop"
	settings.visible = s == "settings"
	hud.visible = s == "" or s == "place"
	hud.menu_button.visible = s == ""
	hud.shop_button.visible = s == ""
	hud.release_all()
	cam.enabled = s == "" or s == "place"
	if s == "map":
		menus.map_view.update()

func go(s, arg = ""):
	audio.play("ui_click")
	if sky_screen == "place":
		end_placement()
	set_screen(s)
	if s == "shop":
		shop.open()
	elif s == "settings":
		settings.open(arg)

func back():
	audio.play("ui_click")
	match sky_screen:
		"":
			go("pause")
		"settings":
			settings.close()
		"shop":
			shop.close()
		"place":
			end_placement()
		_:
			set_screen("")

func on_menu(id, arg):
	match id:
		"resume":
			set_screen("")
		"settings":
			go("settings")
		"hints":
			go("settings", "hints")
		"shop":
			go("shop")
		"map":
			go("map")
		"quit":
			quit()
		"travel":
			travel(arg)
		"place_ok":
			confirm_placement()
		"place_cancel":
			end_placement()
		"place_rotate":
			ghost_rot += PI / 8
			update_ghost()

func travel(p: Vector2):
	# шукаємо вільну точку біля цілі
	var space = get_world().direct_space_state
	world.load_now(Vector3(p.x, 0, p.y), 60.0)
	var spot = p
	for r in range(0, 60, 4):
		var found = false
		for a in 12:
			var q = p + Vector2(r, 0).rotated(a * TAU / 12)
			var y = world.height(q.x, q.y)
			if world.passable(q.x, q.y) and world.surface(q.x, q.y) in [1, 2, 3]:
				spot = q
				found = true
				break
		if found:
			break
	var target = driving if driving else player
	target.translation = Vector3(spot.x, world.height(spot.x, spot.y), spot.y)
	if driving:
		driving.speed = 0
		if driving.implement:
			driving.implement.translation = driving.hitch_point()
			driving.implement.rotation.y = driving.rotation.y
			driving.implement.reset_axle()
		player.translation = driving.translation
	world.load_now(target.translation, min(cfg.v.view_dist, 180.0))
	cam.jump()
	set_screen("")

func quit():
	if cfg.v.autosave:
		save_game()
	cfg.save_file()
	Engine.remove_meta("rl_assets")
	get_tree().quit()

func _notification(what):
	if what == MainLoop.NOTIFICATION_WM_GO_BACK_REQUEST:
		back()
	elif what == MainLoop.NOTIFICATION_WM_QUIT_REQUEST:
		quit()
	elif what == MainLoop.NOTIFICATION_APP_PAUSED:
		save_game()
		cfg.save_file()

# ---------- дії ----------
func on_action(id):
	match id:
		"menu":
			go("pause")
		"shop":
			go("shop")
		"map":
			go("map")
		"use":
			toggle_vehicle()
		"act":
			do_action()

func nearest_vehicle():
	var best = null
	var bd = 1.8      # метрів від борту, а не від центру: працює і для великих комбайнів
	for v in vehicles:
		var d = v.distance_to_body(player.translation)
		if d < bd:
			bd = d
			best = v
	return best

func toggle_vehicle():
	if driving == null:
		var v = nearest_vehicle()
		if carried or v == null:
			return
		driving = v
		last_vehicle = v
		player.visible = false
		player.shape.disabled = true
		cam.target = v
		v.start_engine()
		audio.engine_start()
	else:
		if abs(driving.speed) > 1.0:
			hud.say("Спершу зупиніться")
			return
		var from = driving.translation + Vector3.UP
		var basis = driving.transform.basis
		var side = driving.half_width + 1.0
		for offset in [-basis.x * side, basis.x * side, basis.z * (driving.rear + 1.2), basis.z * (driving.front - 2.2)]:
			var to = from + offset
			if world.passable(to.x, to.z) and get_world().direct_space_state.intersect_ray(from, to, [driving, player]).empty():
				player.translation = Vector3(to.x, world.height(to.x, to.z), to.z)
				player.shape.disabled = false
				player.visible = true
				driving.speed = 0.0
				driving.stop_engine()
				audio.engine_stop()
				driving = null
				cam.target = player
				break
	hud.driving = driving != null
	hud.release_all()

func implement_in_reach():
	if driving == null:
		return null
	var h = driving.hitch_point()
	for i in implements:
		if i.tractor == null and Vector2(i.translation.x - h.x, i.translation.z - h.z).length() < 3.2:
			return i
	return null

func bale_in_reach():
	for b in bales:
		if Vector2(b.translation.x - player.translation.x, b.translation.z - player.translation.z).length() < 2.2:
			return b
	return null

func do_action():
	if driving:
		if driving.implement:
			driving.implement.detach()
			audio.play("hitch")
			hud.say("Знаряддя відчеплено")
		else:
			var i = implement_in_reach()
			if i:
				i.attach(driving)
				audio.play("hitch")
				hud.say("Причеплено: " + Catalog.item(i.id).name)
		return
	if carried:
		var p = player.translation + player.forward() * 1.5
		carried.translation = Vector3(p.x, world.height(p.x, p.z), p.z)
		carried.get_child(1).disabled = false
		carried = null
		return
	var b = bale_in_reach()
	if b:
		carried = b
		b.get_child(1).disabled = true

func update_prompts():
	var p = {}
	if driving:
		p["use"] = "ВИЙТИ"
		if driving.implement:
			p["act"] = "ВІДЧЕПИТИ"
		elif implement_in_reach():
			p["act"] = "ПРИЧЕПИТИ"
	else:
		if nearest_vehicle() and not carried:
			p["use"] = "СІСТИ"
		if carried:
			p["act"] = "ПОКЛАСТИ"
		elif bale_in_reach():
			p["act"] = "УЗЯТИ"
	hud.prompts = p

# ---------- ввід ----------
func _input(e):
	if settings.visible and settings.capture(e):
		get_tree().set_input_as_handled()
		return
	if e is InputEventKey and e.pressed and not e.echo and e.scancode == KEY_ESCAPE:
		get_tree().set_input_as_handled()
		back()

func _unhandled_input(e):
	if e is InputEventKey and e.pressed and not e.echo:
		if sky_screen == "":
			if e.is_action("use"):
				toggle_vehicle()
			elif e.is_action("act"):
				do_action()
			elif e.is_action("shop"):
				go("shop")
			elif e.is_action("map"):
				go("map")
			elif e.is_action("cam_reset"):
				cam.home()
		elif sky_screen == "map" and e.is_action("map"):
			set_screen("")
		elif sky_screen == "shop" and e.is_action("shop"):
			shop.close()
		elif sky_screen == "place":
			if e.scancode == KEY_ENTER:
				confirm_placement()
			elif e.is_action("cam_reset"):
				ghost_rot += PI / 8
				update_ghost()
	elif sky_screen == "place" and ghost:
		if e is InputEventMouseButton and e.pressed and e.button_index == BUTTON_LEFT:
			var p = ground_under(e.position)
			# другий клік у ту саму точку підтверджує
			if ghost_mouse and p.distance_to(ghost_pos) < 0.7:
				confirm_placement()
			else:
				ghost_pos = p
				ghost_mouse = true
				update_ghost()
		elif e is InputEventMouseMotion and e.button_mask == 0 and not OS.has_feature("mobile") and not ghost_mouse:
			ghost_pos = ground_under(e.position)
			update_ghost()

func axis() -> Vector2:
	var k = Vector2(Input.get_action_strength("move_right") - Input.get_action_strength("move_left"), Input.get_action_strength("move_down") - Input.get_action_strength("move_up"))
	return (k + stick_input(hud.stick)).limit_length(1)

# мертва зона джойстика: невеликий зсув пальця під час повороту не повинен давати газ чи гальмо
func stick_input(s: Vector2) -> Vector2:
	var dead_y = 0.35 if driving else 0.12
	return Vector2(sign(s.x) * clamp((abs(s.x) - 0.12) / 0.88, 0.0, 1.0),
		sign(s.y) * clamp((abs(s.y) - dead_y) / (1.0 - dead_y), 0.0, 1.0))

# ---------- цикл ----------
func _physics_process(delta):
	var active = sky_screen == ""
	var k = axis() if active else Vector2.ZERO
	for v in vehicles:
		if v == driving:
			var gas = max(-k.y, 0.0)
			var brake = max(k.y, 0.0)
			if hud.is_held("gas"):
				gas = 1.0
			if hud.is_held("brake"):
				brake = 1.0
			v.drive(gas, brake, clamp(k.x * cfg.v.steer_sens, -1.0, 1.0), delta)
			player.translation = v.translation
		elif abs(v.speed) > 0.01 or v.rpm > 1.0:
			v.drive(0.0, 0.0, 0.0, delta)
	for i in implements:
		i.follow(delta)
	if not driving:
		var right = cam.global_transform.basis.x
		right = Vector3(right.x, 0, right.z).normalized()
		var back_dir = right.cross(Vector3.UP)
		player.move(right * k.x + back_dir * k.y, delta)
		if carried:
			carried.translation = player.translation + player.forward() * 0.9 + Vector3(0, 0.7, 0)

func _process(delta):
	var active = sky_screen == "" or sky_screen == "place"
	var target = driving if driving else player
	var view = target.translation + cam.pan
	world.keep_near = target.translation
	# детальні дерева лише там, де їх реально видно з поточної висоти камери
	world.tree_dist = min(60.0 + cfg.v.view_dist * 0.25, stepify(cam.cur.z * 1.3 + 45.0, 10.0))
	world.update_streaming(view, delta)
	traffic.visible = true
	if sky_screen != "pause" and sky_screen != "settings":
		traffic.update(min(delta, 0.1), view)
	listener.translation = target.translation + Vector3(0, 3, 0)
	listener.rotation.y = deg2rad(cam.cur.x)
	# пошук води для звуку: 4 рази на секунду достатньо
	water_timer -= delta
	if water_timer <= 0.0:
		water_timer = 0.25
		water = 0.0
		for r in [6.0, 18.0, 34.0]:
			for a in 8:
				var q = view + Vector3(r, 0, 0).rotated(Vector3.UP, a * TAU / 8)
				if water == 0.0 and world.ground(q.x, q.z) < world.water_y:
					water = 1.0 - r / 45.0
	audio.update(delta, driving if driving else (last_vehicle if audio.mode == "stopping" else null), world.surface(target.translation.x, target.translation.z), water)
	if sky_screen == "":
		update_prompts()
	elif sky_screen == "place":
		hud.prompts = {}
	hud.player_pos = target.translation
	hud.heading = driving.rotation.y if driving else player.model.rotation.y
	# тіні тим чіткіші, чим ближче камера
	if cfg.v.shadows > 0:
		var want = clamp(cam.cur.z * 2.0 + 28.0, 45.0, cfg.v.shadow_dist + max(0.0, cam.cur.z - 30.0) * 1.5)
		if abs(sun.directional_shadow_max_distance - want) > 3.0:
			sun.directional_shadow_max_distance = want
	save_timer -= delta
	if save_timer <= 0:
		save_timer = 20.0
		if cfg.v.autosave:
			save_game()

func apply_settings():
	var v = cfg.v
	Engine.target_fps = v.fps
	OS.vsync_enabled = v.vsync
	if not OS.has_feature("mobile") and OS.window_fullscreen != v.fullscreen:
		OS.window_fullscreen = v.fullscreen
	sun.shadow_enabled = v.shadows > 0
	sun.directional_shadow_mode = [DirectionalLight.SHADOW_ORTHOGONAL, DirectionalLight.SHADOW_ORTHOGONAL, DirectionalLight.SHADOW_PARALLEL_2_SPLITS, DirectionalLight.SHADOW_PARALLEL_4_SPLITS][v.shadows]
	sun.directional_shadow_blend_splits = v.shadows >= 2
	ProjectSettings.set_setting("rendering/quality/shadows/filter_mode", [0, 0, 2, 2][v.shadows])
	get_viewport().msaa = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][v.msaa]
	cam.fov = v.fov
	cam.dist = clamp(cam.dist, v.min_dist, v.max_dist)
	cam.far = v.view_dist + v.max_dist + 120.0
	world.view_dist = v.view_dist
	world.veg_dist = 45.0 + 45.0 * v.veg
	world.tree_dist = 60.0 + v.view_dist * 0.25
	world.density = v.veg
	env.fog_depth_begin = v.view_dist * 0.55
	env.fog_depth_end = v.view_dist * 1.25
	sun.light_energy = 0.98 * v.brightness
	env.ambient_light_energy = 0.62 * v.brightness
	traffic.count = v.traffic
	audio.apply()
