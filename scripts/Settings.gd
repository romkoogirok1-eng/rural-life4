extends Control
# Вікно налаштувань з вкладками
const UI = preload("res://scripts/UI.gd")
signal changed
signal closed
signal reset_game
var cfg
var tabs = [["graphics", "Графіка"], ["controls", "Керування"], ["audio", "Звук"], ["gameplay", "Гра"], ["camera", "Камера"], ["hints", "Підказки"]]
var current = "graphics"
var body : VBoxContainer
var scroll : ScrollContainer
var tab_buttons = {}
var waiting = ""          # дія, для якої чекаємо нову клавішу
var waiting_button
var confirm_reset = false
var hint_edit : LineEdit

func _ready():
	UI.full(self)
	visible = false
	var dim = ColorRect.new()
	dim.color = Color(0, 0.02, 0.01, 0.55)
	UI.full(dim)
	add_child(dim)
	var panel = PanelContainer.new()
	UI.full(panel, 26)
	add_child(panel)
	var v = VBoxContainer.new()
	v.add_constant_override("separation", 10)
	panel.add_child(v)
	var head = HBoxContainer.new()
	v.add_child(head)
	var back = UI.button(head, "←  Назад", self, "close", [], Vector2(130, 52))
	UI.accent(back)
	var title = UI.label(head, "Налаштування", 24, UI.TEXT, true)
	title.size_flags_horizontal = SIZE_EXPAND_FILL
	title.align = Label.ALIGN_CENTER
	title.valign = Label.VALIGN_CENTER
	UI.button(head, "✕", self, "close", [], Vector2(56, 52))
	var row = HBoxContainer.new()
	row.size_flags_vertical = SIZE_EXPAND_FILL
	row.add_constant_override("separation", 14)
	v.add_child(row)
	var side = VBoxContainer.new()
	side.rect_min_size.x = 170
	side.add_constant_override("separation", 6)
	row.add_child(side)
	for t in tabs:
		var b = UI.button(side, t[1], self, "show_tab", [t[0]], Vector2(0, 48))
		b.align = Button.ALIGN_LEFT
		tab_buttons[t[0]] = b
	scroll = ScrollContainer.new()
	scroll.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.scroll_horizontal_enabled = false
	row.add_child(scroll)
	body = VBoxContainer.new()
	body.size_flags_horizontal = SIZE_EXPAND_FILL
	body.add_constant_override("separation", 8)
	scroll.add_child(body)

func open(tab = ""):
	visible = true
	show_tab(tab if tab != "" else current)

func close():
	waiting = ""
	visible = false
	cfg.save_file()
	emit_signal("closed")

func show_tab(id):
	current = id
	waiting = ""
	confirm_reset = false
	for k in tab_buttons:
		if k == id:
			UI.accent(tab_buttons[k])
		else:
			for s in ["normal", "hover", "pressed"]:
				tab_buttons[k].add_stylebox_override(s, null)
			for s in ["font_color", "font_color_hover", "font_color_pressed"]:
				tab_buttons[k].add_color_override(s, UI.TEXT)
	for c in body.get_children():
		body.remove_child(c)
		c.queue_free()
	call("tab_" + id)
	scroll.scroll_vertical = 0

# ---------- елементи ----------
func row(text) -> HBoxContainer:
	var p = PanelContainer.new()
	p.add_stylebox_override("panel", UI.box(UI.PANEL, 10, 14))
	p.mouse_filter = MOUSE_FILTER_PASS
	body.add_child(p)
	var h = HBoxContainer.new()
	h.rect_min_size.y = 36
	p.add_child(h)
	var l = UI.label(h, text)
	l.rect_min_size.x = 250
	l.size_flags_vertical = SIZE_EXPAND_FILL
	l.valign = Label.VALIGN_CENTER
	return h

func slider(text, key, lo, hi, step, fmt = "%.1f", mult = 1.0):
	var h = row(text)
	var s = HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = step
	s.value = cfg.v[key]
	s.size_flags_horizontal = SIZE_EXPAND_FILL
	s.size_flags_vertical = SIZE_SHRINK_CENTER
	s.focus_mode = FOCUS_NONE
	h.add_child(s)
	var val = UI.label(h, fmt % (cfg.v[key] * mult), 16, UI.ACCENT)
	val.rect_min_size.x = 76
	val.align = Label.ALIGN_RIGHT
	val.valign = Label.VALIGN_CENTER
	s.connect("value_changed", self, "set_value", [key, val, fmt, mult])

func set_value(x, key, val, fmt, mult):
	cfg.v[key] = int(x) if typeof(cfg.DEF[key]) == TYPE_INT else x
	val.text = fmt % (x * mult)
	emit_signal("changed")

func toggle(text, key):
	var h = row(text)
	var sp = Control.new()
	sp.size_flags_horizontal = SIZE_EXPAND_FILL
	h.add_child(sp)
	var b = Button.new()
	b.toggle_mode = true
	b.pressed = cfg.v[key]
	b.text = "Увімк." if b.pressed else "Вимк."
	b.rect_min_size = Vector2(110, 40)
	b.focus_mode = FOCUS_NONE
	b.connect("toggled", self, "set_toggle", [key, b])
	h.add_child(b)

func set_toggle(on, key, b):
	cfg.v[key] = on
	b.text = "Увімк." if on else "Вимк."
	emit_signal("changed")

func choice(text, key, names, values):
	var h = row(text)
	var box = HBoxContainer.new()
	box.size_flags_horizontal = SIZE_EXPAND_FILL
	box.alignment = BoxContainer.ALIGN_END
	h.add_child(box)
	for i in names.size():
		var b = UI.button(box, names[i], self, "pick", [key, values[i]], Vector2(74, 40))
		if cfg.v[key] == values[i]:
			UI.accent(b)

func pick(key, value):
	if key == "quality":
		cfg.preset(value)
	else:
		cfg.v[key] = value
	emit_signal("changed")
	var pos = scroll.scroll_vertical
	show_tab(current)
	yield(get_tree(), "idle_frame")
	scroll.scroll_vertical = pos

func note(text):
	var l = UI.label(body, text, 14, UI.DIM)
	l.autowrap = true

# ---------- вкладки ----------
func tab_graphics():
	choice("Загальна якість", "quality", ["Низька", "Середня", "Висока", "Ультра"], [0, 1, 2, 3])
	choice("Тіні", "shadows", ["Вимк.", "Прості", "М'які", "Найкращі"], [0, 1, 2, 3])
	slider("Дальність тіней", "shadow_dist", 40, 200, 10, "%d м")
	choice("Згладжування (MSAA)", "msaa", ["Вимк.", "2x", "4x"], [0, 1, 2])
	note("Якщо після ввімкнення згладжування зображення стає чорним, поверніть «Вимк.»: не всі драйвери його підтримують.")
	slider("Дальність промальовування", "view_dist", 150, 450, 10, "%d м")
	slider("Густота рослинності", "veg", 0.0, 1.0, 0.1, "%d%%", 100.0)
	slider("Яскравість", "brightness", 0.7, 1.3, 0.05, "%d%%", 100.0)
	choice("Обмеження FPS", "fps", ["30", "60", "120"], [30, 60, 120])
	toggle("Вертикальна синхронізація", "vsync")
	toggle("Повний екран (ПК)", "fullscreen")
	toggle("Показувати FPS", "show_fps")

func tab_controls():
	slider("Чутливість керма", "steer_sens", 0.4, 1.6, 0.1)
	slider("Чутливість обертання камери", "rot_sens", 0.2, 3.0, 0.1)
	choice("Екранні кнопки", "touch_ui", ["Авто", "Завжди", "Ніколи"], [0, 1, 2])
	note("Натисніть на клавішу, щоб призначити іншу. Esc скасовує.")
	for k in cfg.KEYS:
		var h = row(k[1])
		var sp = Control.new()
		sp.size_flags_horizontal = SIZE_EXPAND_FILL
		h.add_child(sp)
		var b = Button.new()
		b.text = OS.get_scancode_string(cfg.keys[k[0]])
		b.rect_min_size = Vector2(150, 40)
		b.focus_mode = FOCUS_NONE
		b.connect("pressed", self, "wait_key", [k[0], b])
		h.add_child(b)

func wait_key(action, b):
	waiting = action
	waiting_button = b
	b.text = "Натисніть…"

func capture(e) -> bool:
	# викликається з Main до всієї іншої обробки клавіш
	if waiting == "" or not (e is InputEventKey and e.pressed):
		return false
	if e.scancode != KEY_ESCAPE:
		for k in cfg.keys:
			if cfg.keys[k] == e.scancode:
				cfg.keys[k] = cfg.keys[waiting]   # обмін, щоб не було дублів
		cfg.keys[waiting] = e.scancode
		cfg.apply_keys()
	waiting = ""
	show_tab(current)
	return true

func tab_audio():
	slider("Загальна гучність", "vol_master", 0.0, 1.0, 0.05, "%d%%", 100.0)
	slider("Двигуни техніки", "vol_engine", 0.0, 1.0, 0.05, "%d%%", 100.0)
	slider("Навколишнє середовище", "vol_ambient", 0.0, 1.0, 0.05, "%d%%", 100.0)
	slider("Шини, авто та інтерфейс", "vol_effects", 0.0, 1.0, 0.05, "%d%%", 100.0)

func tab_gameplay():
	slider("Кількість авто на дорогах", "traffic", 0, 30, 1, "%d")
	toggle("Мінікарта", "minimap")
	toggle("Показувати підказки", "hints")
	toggle("Автозбереження", "autosave")
	var b = UI.button(body, "Почати гру заново (гроші й покупки скинуться)", self, "ask_reset", [], Vector2(0, 48))
	b.name = "reset"

func ask_reset():
	var b = body.get_node("reset")
	if not confirm_reset:
		confirm_reset = true
		b.text = "Натисніть ще раз, щоб підтвердити"
		UI.accent(b)
		return
	emit_signal("reset_game")

func tab_camera():
	slider("Швидкість обертання", "rot_sens", 0.2, 3.0, 0.1)
	slider("Швидкість наближення", "zoom_speed", 0.3, 2.0, 0.1)
	slider("Швидкість переміщення", "pan_speed", 0.2, 3.0, 0.1)
	slider("Плавність", "smooth", 4, 20, 1, "%d")
	slider("Мінімальна відстань", "min_dist", 5, 20, 1, "%d м")
	slider("Максимальна відстань", "max_dist", 30, 180, 5, "%d м")
	slider("Кут огляду (FOV)", "fov", 35, 70, 1, "%d°")
	toggle("Камера слідує за трактором", "follow_cam")
	toggle("Інверсія по горизонталі", "invert")
	toggle("Інверсія по вертикалі", "invert_y")
	UI.button(body, "Скинути всі налаштування", self, "reset_settings")

func reset_settings():
	cfg.reset()
	emit_signal("changed")
	show_tab(current)

func tab_hints():
	toggle("Показувати підказки під час гри", "hints")
	slider("Зміна підказки кожні", "hint_time", 6, 40, 1, "%d с")
	var h = HBoxContainer.new()
	body.add_child(h)
	hint_edit = LineEdit.new()
	hint_edit.placeholder_text = "Текст вашої підказки…"
	hint_edit.size_flags_horizontal = SIZE_EXPAND_FILL
	hint_edit.rect_min_size.y = 46
	hint_edit.max_length = 140
	hint_edit.connect("text_entered", self, "add_hint")
	h.add_child(hint_edit)
	UI.accent(UI.button(h, "+ Додати", self, "add_hint", [""], Vector2(120, 46)))
	for i in cfg.hints.size():
		var hint = cfg.hints[i]
		var r = PanelContainer.new()
		r.add_stylebox_override("panel", UI.box(UI.PANEL, 10, 12))
		r.mouse_filter = MOUSE_FILTER_PASS
		body.add_child(r)
		var line = HBoxContainer.new()
		r.add_child(line)
		var l = UI.label(line, hint.text, 15, UI.TEXT if hint.on else UI.DIM)
		l.autowrap = true
		l.size_flags_horizontal = SIZE_EXPAND_FILL
		l.rect_min_size.y = 40
		l.valign = Label.VALIGN_CENTER
		var on = UI.button(line, "Увімк." if hint.on else "Вимк.", self, "hint_toggle", [i], Vector2(84, 42))
		if hint.on:
			UI.accent(on)
		UI.button(line, "Видалити", self, "hint_delete", [i], Vector2(100, 42))
	if cfg.hints.empty():
		note("Список порожній.")

func add_hint(_t = ""):
	var t = hint_edit.text.strip_edges()
	if t == "":
		return
	cfg.hints.append({"text": t, "on": true})
	emit_signal("changed")
	show_tab("hints")

func hint_toggle(i):
	cfg.hints[i].on = not cfg.hints[i].on
	emit_signal("changed")
	show_tab("hints")

func hint_delete(i):
	cfg.hints.remove(i)
	emit_signal("changed")
	show_tab("hints")
