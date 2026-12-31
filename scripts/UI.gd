extends Reference
# Спільний стиль інтерфейсу
const BG = Color(0.075, 0.095, 0.085, 0.96)
const PANEL = Color(0.13, 0.16, 0.145, 1.0)
const PANEL2 = Color(0.18, 0.22, 0.195, 1.0)
const ACCENT = Color(0.96, 0.74, 0.22)
const TEXT = Color(0.94, 0.95, 0.90)
const DIM = Color(0.66, 0.70, 0.64)

static func box(color, radius = 12, pad = 10, border = Color(0, 0, 0, 0), bw = 0) -> StyleBoxFlat:
	var s = StyleBoxFlat.new()
	s.bg_color = color
	s.set_corner_radius_all(radius)
	s.content_margin_left = pad
	s.content_margin_right = pad
	s.content_margin_top = pad * 0.6
	s.content_margin_bottom = pad * 0.6
	s.border_color = border
	s.set_border_width_all(bw)
	s.anti_aliasing = true
	return s

static func font(size: int, bold = false) -> DynamicFont:
	var f = DynamicFont.new()
	f.font_data = load("res://fonts/DejaVuSans.ttf")
	f.size = size
	f.use_filter = true
	if bold:
		f.outline_size = 1
		f.outline_color = Color(1, 1, 1, 0.35)
	return f

static func theme() -> Theme:
	var t = Theme.new()
	t.default_font = font(16)
	for cls in ["Button", "OptionButton"]:
		t.set_stylebox("normal", cls, box(PANEL2, 10, 14))
		t.set_stylebox("hover", cls, box(PANEL2.lightened(0.10), 10, 14))
		t.set_stylebox("pressed", cls, box(ACCENT.darkened(0.12), 10, 14))
		t.set_stylebox("disabled", cls, box(Color(0.14, 0.16, 0.15, 0.8), 10, 14))
		t.set_stylebox("focus", cls, StyleBoxEmpty.new())
		t.set_color("font_color", cls, TEXT)
		t.set_color("font_color_hover", cls, Color.white)
		t.set_color("font_color_pressed", cls, Color(0.1, 0.09, 0.05))
		t.set_color("font_color_disabled", cls, Color(0.5, 0.52, 0.5))
	t.set_stylebox("panel", "PanelContainer", box(BG, 18, 14))
	t.set_stylebox("panel", "PopupMenu", box(PANEL2, 8, 8))
	t.set_constant("vseparation", "PopupMenu", 14)
	t.set_color("font_color", "Label", TEXT)
	t.set_stylebox("normal", "LineEdit", box(Color(0.06, 0.08, 0.07), 10, 10, PANEL2.lightened(0.2), 1))
	t.set_stylebox("focus", "LineEdit", box(Color(0, 0, 0, 0), 10, 10, ACCENT, 1))
	var track = box(Color(0.05, 0.07, 0.06), 6, 0)
	track.content_margin_top = 5
	track.content_margin_bottom = 5
	var fill = box(ACCENT.darkened(0.1), 6, 0)
	fill.content_margin_top = 5
	fill.content_margin_bottom = 5
	t.set_stylebox("slider", "HSlider", track)
	t.set_stylebox("grabber_area", "HSlider", fill)
	t.set_stylebox("grabber_area_highlight", "HSlider", fill)
	var knob = dot(26, TEXT)
	t.set_icon("grabber", "HSlider", knob)
	t.set_icon("grabber_highlight", "HSlider", dot(28, Color.white))
	for n in ["scroll", "scroll_focus"]:
		var s = box(Color(0, 0, 0, 0.2), 4, 0)
		s.content_margin_left = 4
		s.content_margin_right = 4
		t.set_stylebox(n, "VScrollBar", s)
	for n in ["grabber", "grabber_highlight", "grabber_pressed"]:
		t.set_stylebox(n, "VScrollBar", box(PANEL2.lightened(0.25), 4, 0))
	return t

static func dot(size: int, color: Color) -> ImageTexture:
	var img = Image.new()
	img.create(size, size, false, Image.FORMAT_RGBA8)
	img.lock()
	var c = (size - 1) / 2.0
	for x in size:
		for y in size:
			var a = clamp(c - Vector2(x - c, y - c).length() + 0.5, 0.0, 1.0)
			img.set_pixel(x, y, Color(color.r, color.g, color.b, a))
	img.unlock()
	var t = ImageTexture.new()
	t.create_from_image(img, Texture.FLAG_FILTER)
	return t

static func label(parent, text, size = 16, color = TEXT, bold = false) -> Label:
	var l = Label.new()
	l.text = text
	if size != 16 or bold:
		l.add_font_override("font", font(size, bold))
	l.add_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	return l

static func button(parent, text, target, method, binds = [], min_size = Vector2(0, 46)) -> Button:
	var b = Button.new()
	b.text = text
	b.rect_min_size = min_size
	b.focus_mode = Control.FOCUS_NONE
	b.connect("pressed", target, method, binds)
	parent.add_child(b)
	return b

static func accent(b: Button):
	b.add_stylebox_override("normal", box(ACCENT, 10, 14))
	b.add_stylebox_override("hover", box(ACCENT.lightened(0.15), 10, 14))
	b.add_stylebox_override("pressed", box(ACCENT.darkened(0.25), 10, 14))
	for n in ["font_color", "font_color_hover", "font_color_pressed"]:
		b.add_color_override(n, Color(0.13, 0.10, 0.02))

static func full(c: Control, margin = 0):
	c.anchor_right = 1
	c.anchor_bottom = 1
	c.margin_left = margin
	c.margin_top = margin
	c.margin_right = -margin
	c.margin_bottom = -margin

static func screen(parent, dim = 0.45) -> Control:
	var root = ColorRect.new()
	root.color = Color(0, 0.02, 0.01, dim)
	full(root)
	root.visible = false
	parent.add_child(root)
	return root
