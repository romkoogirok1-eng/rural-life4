extends Control
# Ігровий інтерфейс: баланс, магазин, меню, мінікарта, кнопки дій, підказка
const UI = preload("res://scripts/UI.gd")
const Economy = preload("res://scripts/Economy.gd")
signal action(id)
var cfg
var world
var stick = Vector2.ZERO
var stick_id = -1
var held = {}
var driving = false
var prompts = {}       # доступні контекстні дії: id -> напис
var money_label
var menu_button
var shop_button
var fps_label
var toast
var toast_time = 0.0
var hint_box
var hint_label
var hint_index = -1
var hint_timer = 4.0
var mini
var heading = 0.0
var player_pos = Vector3.ZERO
var cam_yaw = 0.0
var cam
var map_texture
var font
var small

func _ready():
	UI.full(self)
	mouse_filter = MOUSE_FILTER_IGNORE
	font = UI.font(17, true)
	small = UI.font(14, false)
	map_texture = load("res://assets/tex/map.png")
	menu_button = UI.button(self, "≡  Меню", self, "emit", ["menu"], Vector2(120, 52))
	menu_button.rect_position = Vector2(12, 12)
	var top = HBoxContainer.new()
	top.anchor_left = 1
	top.anchor_right = 1
	top.margin_right = -12
	top.margin_left = -12
	top.margin_top = 12
	top.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	top.add_constant_override("separation", 10)
	add_child(top)
	var chip = PanelContainer.new()
	chip.add_stylebox_override("panel", UI.box(Color(0.07, 0.09, 0.08, 0.85), 26, 20, UI.ACCENT, 1))
	top.add_child(chip)
	money_label = UI.label(chip, "", 21, UI.ACCENT, true)
	money_label.valign = Label.VALIGN_CENTER
	shop_button = UI.button(top, "МАГАЗИН", self, "emit", ["shop"], Vector2(150, 52))
	UI.accent(shop_button)
	shop_button.add_font_override("font", UI.font(19, true))
	mini = Control.new()
	mini.anchor_left = 1
	mini.anchor_right = 1
	mini.margin_left = -162
	mini.margin_right = -12
	mini.margin_top = 74
	mini.margin_bottom = 224
	mini.rect_clip_content = true
	mini.connect("draw", self, "draw_mini")
	mini.connect("gui_input", self, "mini_input")
	add_child(mini)
	fps_label = UI.label(self, "", 14, UI.TEXT)
	fps_label.rect_position = Vector2(16, 70)
	toast = PanelContainer.new()
	toast.add_stylebox_override("panel", UI.box(Color(0.07, 0.09, 0.08, 0.92), 14, 18))
	toast.anchor_left = 0.5
	toast.anchor_right = 0.5
	toast.margin_top = 76
	toast.grow_horizontal = Control.GROW_DIRECTION_BOTH
	toast.mouse_filter = MOUSE_FILTER_IGNORE
	toast.visible = false
	add_child(toast)
	UI.label(toast, "", 17)
	hint_box = PanelContainer.new()
	hint_box.add_stylebox_override("panel", UI.box(Color(0.07, 0.09, 0.08, 0.8), 14, 12))
	hint_box.anchor_left = 0.5
	hint_box.anchor_right = 0.5
	hint_box.margin_left = -250
	hint_box.margin_right = 250
	hint_box.margin_top = 10
	hint_box.visible = false
	add_child(hint_box)
	var h = HBoxContainer.new()
	hint_box.add_child(h)
	hint_label = UI.label(h, "", 14)
	hint_label.autowrap = true
	hint_label.rect_min_size = Vector2(300, 40)
	hint_label.size_flags_horizontal = SIZE_EXPAND_FILL
	hint_label.valign = Label.VALIGN_CENTER
	UI.button(h, "✕", self, "hide_hint", [], Vector2(44, 40))

func emit(id):
	emit_signal("action", id)

func set_money(n):
	money_label.text = Economy.format(n)

func say(text, time = 3.0):
	toast.get_child(0).text = text
	toast.visible = true
	toast.rect_size = Vector2.ZERO
	toast_time = time

func touch_ui() -> bool:
	if cfg.v.touch_ui == 0:
		return OS.has_touchscreen_ui_hint() and OS.has_feature("mobile")
	return cfg.v.touch_ui == 1

func buttons():
	var s = get_viewport_rect().size
	var b = {}
	if not touch_ui():
		return b
	if prompts.has("use"):
		b["use"] = [Vector2(s.x - 86, s.y - 268), 52, prompts.use]
	if prompts.has("act"):
		b["act"] = [Vector2(s.x - (232 if driving else 100), s.y - (232 if driving else 110)), 56 if driving else 66, prompts.act]
	if driving:
		b["gas"] = [Vector2(s.x - 98, s.y - 108), 74, "ГАЗ"]
		b["brake"] = [Vector2(s.x - 262, s.y - 80), 62, "ГАЛЬМО"]
	return b

func center():
	return Vector2(140, get_viewport_rect().size.y - 130)

func release_all():
	held.clear()
	stick_id = -1
	stick = Vector2.ZERO

func _input(e):
	if not visible:
		return
	if e is InputEventScreenTouch:
		if not e.pressed:
			held.erase(e.index)
			if e.index == stick_id:
				stick_id = -1
				stick = Vector2.ZERO
			cam.release(e.index)
			return
		var b = buttons()
		for id in b:
			if e.position.distance_to(b[id][0]) <= b[id][1]:
				held[e.index] = id
				get_tree().set_input_as_handled()
				emit_signal("action", id)
				return
		if touch_ui() and e.position.distance_to(center()) < 150:
			stick_id = e.index
			get_tree().set_input_as_handled()
			stick = ((e.position - center()) / 80).limit_length(1)
	elif e is InputEventScreenDrag:
		if e.index == stick_id:
			get_tree().set_input_as_handled()
			stick = ((e.position - center()) / 80).limit_length(1)
		elif held.has(e.index):
			get_tree().set_input_as_handled()

func is_held(id):
	return id in held.values()

func hide_hint():
	hint_box.visible = false
	hint_timer = cfg.v.hint_time

func update_hint(delta):
	if not cfg.v.hints:
		hint_box.visible = false
		return
	hint_timer -= delta
	if hint_timer > 0:
		return
	if hint_box.visible:
		hint_box.visible = false
		hint_timer = cfg.v.hint_time * 1.5
		return
	var on = []
	for h in cfg.hints:
		if h.on:
			on.append(h.text)
	if on.empty():
		hint_timer = 5.0
		return
	hint_index = (hint_index + 1) % on.size()
	hint_label.text = on[hint_index]
	hint_box.visible = true
	hint_box.rect_size.y = 0
	hint_timer = cfg.v.hint_time

func _process(delta):
	if toast.visible:
		toast_time -= delta
		toast.visible = toast_time > 0
	update_hint(delta)
	# підказка стоїть між кнопкою меню та блоком балансу
	var w = get_viewport_rect().size.x
	hint_box.margin_left = -w / 2 + 144
	hint_box.margin_right = w / 2 - 420
	if hint_box.visible:
		hint_box.rect_size.y = 0
	mini.visible = cfg.v.minimap
	fps_label.visible = cfg.v.show_fps
	if cfg.v.show_fps:
		fps_label.text = "FPS %d" % Engine.get_frames_per_second()
	update()
	mini.update()

func world_to_map(p: Vector3) -> Vector2:
	return Vector2(p.x + world.HALF, p.z + world.HALF) / (world.HALF * 2.0)

func draw_mini():
	var size = mini.rect_size
	var uv = world_to_map(player_pos)
	var tsize = map_texture.get_size()
	var span = 0.2 * tsize.x
	mini.draw_texture_rect_region(map_texture, Rect2(Vector2.ZERO, size), Rect2(uv * tsize - Vector2(span, span) / 2, Vector2(span, span)))
	mini.draw_rect(Rect2(Vector2.ZERO, size), Color(0.95, 0.9, 0.7, 0.8), false, 2.0)
	arrow(mini, size / 2, heading, 9)

func arrow(on, p: Vector2, yaw: float, r: float):
	var f = Vector2(-sin(yaw), -cos(yaw))
	var s = Vector2(-f.y, f.x)
	on.draw_colored_polygon(PoolVector2Array([p + f * r * 1.4, p - f * r + s * r * 0.8, p - f * r * 0.4, p - f * r - s * r * 0.8]), Color(1, 0.25, 0.15))

func mini_input(e):
	if e is InputEventMouseButton and e.pressed and e.button_index == BUTTON_LEFT:
		emit_signal("action", "map")

func text_in(pos, radius, text, f):
	var size = f.get_string_size(text)
	draw_string(f, pos - Vector2(size.x / 2, -size.y * 0.3), text, Color(1, 1, 1, 0.95))

func _draw():
	if touch_ui():
		var c = center()
		draw_circle(c, 92, Color(0, 0, 0, 0.25))
		draw_arc(c, 92, 0, TAU, 48, Color(1, 1, 1, 0.35), 2.0, true)
		draw_circle(c + stick * 66, 40, Color(1, 1, 1, 0.6))
		var b = buttons()
		for id in b:
			var on = is_held(id)
			draw_circle(b[id][0], b[id][1], Color(0.96, 0.74, 0.22, 0.75) if on else Color(0.05, 0.07, 0.06, 0.6))
			draw_arc(b[id][0], b[id][1], 0, TAU, 48, Color(1, 1, 1, 0.5), 2.0, true)
			text_in(b[id][0], b[id][1], b[id][2], font)
	elif not prompts.empty():
		# на ПК — лише компактна підказка дії внизу
		var parts = []
		for id in prompts:
			parts.append("%s — %s" % [OS.get_scancode_string(cfg.keys[id]), prompts[id].to_lower()])
		var t = PoolStringArray(parts).join("     ")
		var size = font.get_string_size(t)
		var s = get_viewport_rect().size
		draw_style_box(UI.box(Color(0.07, 0.09, 0.08, 0.8), 18, 16), Rect2(s.x / 2 - size.x / 2 - 18, s.y - 58, size.x + 36, 40))
		draw_string(font, Vector2(s.x / 2 - size.x / 2, s.y - 32), t, UI.TEXT)
