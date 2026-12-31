extends Control
# Магазин: категорії, картки товарів, 3D-перегляд, купівля
const UI = preload("res://scripts/UI.gd")
const A = preload("res://scripts/Assets.gd")
const Catalog = preload("res://scripts/Catalog.gd")
const Economy = preload("res://scripts/Economy.gd")
signal closed
signal buy(item)
var eco
var cat = "tractor"
var selected = null
var cat_buttons = {}
var grid : GridContainer
var scroll : ScrollContainer
var cards = {}
var viewport : Viewport
var view : ViewportContainer
var turntable = Spatial.new()
var pcam : Camera
var yaw = 35.0
var pitch = 22.0
var zoom = 1.0
var radius = 3.0
var height = 1.0
var idle = 0.0
var name_label
var desc_label
var specs_box
var price_label
var buy_button
var money_label
var message

func _ready():
	UI.full(self)
	visible = false
	var bg = ColorRect.new()
	bg.color = Color(0.055, 0.07, 0.062, 0.985)
	UI.full(bg)
	add_child(bg)
	var v = VBoxContainer.new()
	UI.full(v, 14)
	v.add_constant_override("separation", 10)
	add_child(v)
	var head = HBoxContainer.new()
	head.add_constant_override("separation", 14)
	v.add_child(head)
	var back = UI.button(head, "←  Назад", self, "close", [], Vector2(130, 52))
	UI.accent(back)
	var title = UI.label(head, "МАГАЗИН", 28, UI.ACCENT, true)
	title.size_flags_horizontal = SIZE_EXPAND_FILL
	title.valign = Label.VALIGN_CENTER
	var chip = PanelContainer.new()
	chip.add_stylebox_override("panel", UI.box(UI.PANEL2, 24, 20, UI.ACCENT, 1))
	head.add_child(chip)
	money_label = UI.label(chip, "", 20, UI.ACCENT, true)
	money_label.valign = Label.VALIGN_CENTER
	UI.button(head, "✕", self, "close", [], Vector2(56, 52))
	var row = HBoxContainer.new()
	row.size_flags_vertical = SIZE_EXPAND_FILL
	row.add_constant_override("separation", 12)
	v.add_child(row)
	var side = VBoxContainer.new()
	side.rect_min_size.x = 178
	side.add_constant_override("separation", 5)
	row.add_child(side)
	for c in Catalog.CATS:
		var b = UI.button(side, c[1], self, "show_category", [c[0]], Vector2(0, 46))
		b.align = Button.ALIGN_LEFT
		b.size_flags_vertical = SIZE_EXPAND_FILL
		b.clip_text = true
		cat_buttons[c[0]] = b
	scroll = ScrollContainer.new()
	scroll.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.scroll_horizontal_enabled = false
	row.add_child(scroll)
	grid = GridContainer.new()
	grid.columns = 2
	grid.size_flags_horizontal = SIZE_EXPAND_FILL
	grid.add_constant_override("hseparation", 8)
	grid.add_constant_override("vseparation", 8)
	scroll.add_child(grid)
	build_detail(row)
	message = UI.label(self, "", 18, UI.TEXT, true)
	message.anchor_right = 1
	message.anchor_top = 1
	message.anchor_bottom = 1
	message.margin_top = -46
	message.align = Label.ALIGN_CENTER

func build_detail(row):
	var panel = PanelContainer.new()
	panel.rect_min_size.x = 380
	panel.add_stylebox_override("panel", UI.box(UI.PANEL, 16, 12))
	row.add_child(panel)
	var v = VBoxContainer.new()
	v.add_constant_override("separation", 6)
	panel.add_child(v)
	view = ViewportContainer.new()
	view.stretch = true
	view.rect_min_size = Vector2(0, 190)
	view.size_flags_vertical = SIZE_EXPAND_FILL
	view.connect("gui_input", self, "view_input")
	v.add_child(view)
	viewport = Viewport.new()
	viewport.own_world = true
	viewport.msaa = Viewport.MSAA_DISABLED
	viewport.render_target_update_mode = Viewport.UPDATE_DISABLED
	view.add_child(viewport)
	var env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.62, 0.74, 0.86)
	env.ambient_light_color = Color(0.75, 0.80, 0.92)
	env.ambient_light_energy = 0.6
	var we = WorldEnvironment.new()
	we.environment = env
	viewport.add_child(we)
	var sun = DirectionalLight.new()
	sun.rotation_degrees = Vector3(-45, -30, 0)
	sun.light_color = Color(1.0, 0.94, 0.82)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 35
	sun.shadow_bias = 0.1
	viewport.add_child(sun)
	var floor_mesh = CylinderMesh.new()
	floor_mesh.top_radius = 1.0
	floor_mesh.bottom_radius = 1.0
	floor_mesh.height = 0.1
	floor_mesh.radial_segments = 48
	var fm = SpatialMaterial.new()
	fm.albedo_color = Color(0.45, 0.47, 0.42)
	var disc = MeshInstance.new()
	disc.name = "disc"
	disc.mesh = floor_mesh
	disc.material_override = fm
	disc.translation.y = -0.06
	viewport.add_child(disc)
	viewport.add_child(turntable)
	pcam = Camera.new()
	pcam.fov = 35
	viewport.add_child(pcam)
	var zr = HBoxContainer.new()
	v.add_child(zr)
	var hint = UI.label(zr, "Тягніть, щоб оглянути", 13, UI.DIM)
	hint.size_flags_horizontal = SIZE_EXPAND_FILL
	UI.button(zr, "−", self, "zoom_by", [1.18], Vector2(48, 36))
	UI.button(zr, "+", self, "zoom_by", [0.85], Vector2(48, 36))
	name_label = UI.label(v, "", 21, UI.TEXT, true)
	desc_label = UI.label(v, "", 13, UI.DIM)
	desc_label.autowrap = true
	desc_label.rect_min_size.y = 34
	specs_box = GridContainer.new()
	specs_box.columns = 2
	specs_box.add_constant_override("hseparation", 24)
	specs_box.add_constant_override("vseparation", 0)
	v.add_child(specs_box)
	var bottom = HBoxContainer.new()
	v.add_child(bottom)
	price_label = UI.label(bottom, "", 22, UI.ACCENT, true)
	price_label.size_flags_horizontal = SIZE_EXPAND_FILL
	price_label.valign = Label.VALIGN_CENTER
	buy_button = UI.button(bottom, "КУПИТИ", self, "press_buy", [], Vector2(180, 54))
	UI.accent(buy_button)

func open():
	visible = true
	viewport.render_target_update_mode = Viewport.UPDATE_ALWAYS
	message.text = ""
	show_category(cat)

func close():
	visible = false
	viewport.render_target_update_mode = Viewport.UPDATE_DISABLED
	emit_signal("closed")

func show_category(id):
	cat = id
	for k in cat_buttons:
		if k == id:
			UI.accent(cat_buttons[k])
		else:
			for s in ["normal", "hover", "pressed"]:
				cat_buttons[k].add_stylebox_override(s, null)
			for s in ["font_color", "font_color_hover", "font_color_pressed"]:
				cat_buttons[k].add_color_override(s, UI.TEXT)
	for c in grid.get_children():
		grid.remove_child(c)
		c.queue_free()
	cards = {}
	var first = null
	for it in Catalog.ITEMS:
		if it.cat != id:
			continue
		if first == null:
			first = it
		cards[it.id] = card(it)
	scroll.scroll_vertical = 0
	select(first)

func card(it) -> Button:
	var b = Button.new()
	b.rect_min_size = Vector2(0, 150)
	b.size_flags_horizontal = SIZE_EXPAND_FILL
	b.focus_mode = FOCUS_NONE
	b.mouse_filter = MOUSE_FILTER_PASS
	b.connect("pressed", self, "select", [it])
	grid.add_child(b)
	var v = VBoxContainer.new()
	UI.full(v, 6)
	v.mouse_filter = MOUSE_FILTER_IGNORE
	v.add_constant_override("separation", 2)
	b.add_child(v)
	var pic = TextureRect.new()
	var path = "res://assets/thumbs/%s.png" % it.id
	if ResourceLoader.exists(path):
		pic.texture = load(path)
	pic.expand = true
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	pic.size_flags_vertical = SIZE_EXPAND_FILL
	pic.mouse_filter = MOUSE_FILTER_IGNORE
	v.add_child(pic)
	var n = UI.label(v, it.name, 14, UI.TEXT, true)
	n.align = Label.ALIGN_CENTER
	n.clip_text = true
	var p = UI.label(v, Economy.format(it.price), 15, UI.ACCENT if eco.can_buy(it) else Color(0.9, 0.42, 0.35))
	p.align = Label.ALIGN_CENTER
	return b

func select(it):
	selected = it
	for k in cards:
		cards[k].add_stylebox_override("normal", UI.box(UI.PANEL2.lightened(0.12) if k == it.id else UI.PANEL, 12, 6, UI.ACCENT, 2 if k == it.id else 0))
		cards[k].add_stylebox_override("hover", UI.box(UI.PANEL2, 12, 6, UI.ACCENT, 2 if k == it.id else 1))
		cards[k].add_stylebox_override("pressed", UI.box(UI.PANEL2, 12, 6, UI.ACCENT, 2))
	for c in turntable.get_children():
		turntable.remove_child(c)
		c.queue_free()
	var m = A.model(it.id)
	var node = A.spawn(it.id, turntable)
	var center = (m.lo + m.hi) * 0.5
	node.translation = Vector3(-center.x, 0, -center.z)
	var size = m.hi - m.lo
	height = size.y * 0.45
	radius = max(Vector2(size.x, size.z).length() * 0.5, size.y * 0.55)
	viewport.get_node("disc").scale = Vector3(radius * 1.15, 1, radius * 1.15)
	zoom = 1.0
	yaw = 215.0 if Catalog.kind(it) != "building" else 30.0
	pitch = 22.0
	name_label.text = it.name
	desc_label.text = it.desc
	for c in specs_box.get_children():
		specs_box.remove_child(c)
		c.queue_free()
	for s in it.specs:
		UI.label(specs_box, s[0], 14, UI.DIM)
		UI.label(specs_box, s[1], 14, UI.TEXT)
	price_label.text = Economy.format(it.price)
	refresh()

func refresh():
	money_label.text = Economy.format(eco.money)
	if selected:
		var ok = eco.can_buy(selected)
		buy_button.text = ("РОЗМІСТИТИ" if Catalog.kind(selected) == "building" else "КУПИТИ") if ok else "Бракує коштів"
		buy_button.disabled = not ok

func press_buy():
	if selected:
		emit_signal("buy", selected)

func say(text):
	message.text = text

func zoom_by(f):
	zoom = clamp(zoom * f, 0.5, 1.8)
	idle = 0.0

func view_input(e):
	if e is InputEventMouseMotion and e.button_mask & BUTTON_MASK_LEFT:
		yaw -= e.relative.x * 0.6
		pitch = clamp(pitch + e.relative.y * 0.4, 5, 70)
		idle = 0.0
	elif e is InputEventMouseButton and e.pressed:
		if e.button_index == BUTTON_WHEEL_UP:
			zoom_by(0.9)
		elif e.button_index == BUTTON_WHEEL_DOWN:
			zoom_by(1.1)

func _process(delta):
	if not visible:
		return
	idle += delta
	if idle > 2.5:
		yaw += delta * 18.0
	var d = radius * 3.6 * zoom
	var p = deg2rad(pitch)
	var y = deg2rad(yaw)
	var target = Vector3(0, height, 0)
	pcam.translation = target + Vector3(sin(y) * cos(p), sin(p), cos(y) * cos(p)) * d
	pcam.look_at(target, Vector3.UP)
