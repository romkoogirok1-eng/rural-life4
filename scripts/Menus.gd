extends Control
# Меню паузи, велика карта та панель розміщення будівлі
const UI = preload("res://scripts/UI.gd")
signal action(id, arg)
var world
var hud
var pause : Control
var map : Control
var map_view : Control
var place_bar : Control
var place_label
var map_font : DynamicFont   # має жити, поки карта на екрані

func _ready():
	UI.full(self)
	map_font = UI.font(15, true)
	mouse_filter = MOUSE_FILTER_IGNORE
	pause = UI.screen(self, 0.55)
	var center = CenterContainer.new()
	UI.full(center)
	pause.add_child(center)
	var panel = PanelContainer.new()
	center.add_child(panel)
	var v = VBoxContainer.new()
	v.rect_min_size.x = 320
	v.add_constant_override("separation", 8)
	panel.add_child(v)
	var t = UI.label(v, "RURAL LIFE", 30, UI.ACCENT, true)
	t.align = Label.ALIGN_CENTER
	UI.accent(UI.button(v, "Продовжити", self, "send", ["resume", null], Vector2(0, 54)))
	for b in [["Налаштування", "settings"], ["Магазин", "shop"], ["Карта", "map"], ["Підказки", "hints"], ["Вийти з гри", "quit"]]:
		UI.button(v, b[0], self, "send", [b[1], null], Vector2(0, 50))
	map = UI.screen(self, 0.8)
	map_view = Control.new()
	UI.full(map_view, 16)
	map_view.margin_right = -240
	map_view.connect("draw", self, "draw_map")
	map.add_child(map_view)
	var side = VBoxContainer.new()
	side.anchor_left = 1
	side.anchor_right = 1
	side.anchor_bottom = 1
	side.margin_left = -224
	side.margin_right = -16
	side.margin_top = 16
	side.margin_bottom = -16
	side.add_constant_override("separation", 6)
	map.add_child(side)
	UI.accent(UI.button(side, "←  Назад", self, "send", ["resume", null], Vector2(0, 52)))
	UI.label(side, "Швидке переміщення", 14, UI.DIM)
	UI.button(side, "Моя ферма", self, "send", ["travel", Vector2(-4, 9)], Vector2(0, 46))
	for vl in world.info.villages:
		UI.button(side, vl.name, self, "send", ["travel", Vector2(vl.x, vl.z)], Vector2(0, 46))
	place_bar = Control.new()
	UI.full(place_bar)
	place_bar.mouse_filter = MOUSE_FILTER_IGNORE
	place_bar.visible = false
	add_child(place_bar)
	var bar = HBoxContainer.new()
	bar.anchor_left = 0.5
	bar.anchor_right = 0.5
	bar.anchor_top = 1
	bar.anchor_bottom = 1
	bar.margin_top = -84
	bar.margin_bottom = -18
	bar.grow_horizontal = Control.GROW_DIRECTION_BOTH
	bar.add_constant_override("separation", 12)
	place_bar.add_child(bar)
	UI.button(bar, "✕  Скасувати", self, "send", ["place_cancel", null], Vector2(170, 64))
	UI.button(bar, "↻  Повернути", self, "send", ["place_rotate", null], Vector2(170, 64))
	UI.accent(UI.button(bar, "✓  Поставити", self, "send", ["place_ok", null], Vector2(190, 64)))
	place_label = UI.label(place_bar, "", 18, UI.TEXT, true)
	place_label.anchor_right = 1
	place_label.margin_top = 84
	place_label.align = Label.ALIGN_CENTER

func send(id, arg):
	emit_signal("action", id, arg)

func map_rect() -> Rect2:
	var s = min(map_view.rect_size.x, map_view.rect_size.y)
	return Rect2((map_view.rect_size - Vector2(s, s)) / 2, Vector2(s, s))

func draw_map():
	var r = map_rect()
	map_view.draw_texture_rect(hud.map_texture, r, false)
	map_view.draw_rect(r, Color(0.95, 0.9, 0.7), false, 2.0)
	var f = map_font
	var names = [["Моя ферма", Vector2(0, 0)]]
	for vl in world.info.villages:
		names.append([vl.name, Vector2(vl.x, vl.z)])
	for n in names:
		var p = r.position + (n[1] + Vector2(world.HALF, world.HALF)) / (world.HALF * 2) * r.size
		var size = f.get_string_size(n[0])
		map_view.draw_style_box(UI.box(Color(0.05, 0.07, 0.06, 0.75), 8, 4), Rect2(p - Vector2(size.x / 2 + 6, 30), Vector2(size.x + 12, 22)))
		map_view.draw_string(f, p - Vector2(size.x / 2, 13), n[0], UI.TEXT)
	hud.arrow(map_view, r.position + hud.world_to_map(hud.player_pos) * r.size, hud.heading, 10)
