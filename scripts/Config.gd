extends Reference
# Налаштування: значення за замовчуванням, збереження, клавіші, підказки
const PATH = "user://settings.cfg"
const DEF = {
	"ver": 3, "quality": 1, "shadows": 1, "shadow_dist": 60.0, "msaa": 0, "view_dist": 170.0, "veg": 0.5, "fps": 60, "vsync": true, "fullscreen": false, "brightness": 1.0, "show_fps": false,
	"rot_sens": 1.0, "pan_speed": 1.0, "zoom_speed": 1.0, "min_dist": 8.0, "max_dist": 90.0, "invert": false, "invert_y": false, "fov": 45.0, "smooth": 10.0,
	"vol_master": 0.8, "vol_engine": 0.8, "vol_ambient": 0.6, "vol_effects": 0.7,
	"traffic": 8, "hints": true, "hint_time": 14.0, "minimap": true, "touch_ui": 0, "steer_sens": 1.0, "follow_cam": true, "autosave": true,
}
const KEYS = [
	["move_up", "Вперед / газ", KEY_W, KEY_UP], ["move_down", "Назад / гальмо", KEY_S, KEY_DOWN],
	["move_left", "Ліворуч", KEY_A, KEY_LEFT], ["move_right", "Праворуч", KEY_D, KEY_RIGHT],
	["use", "Сісти / вийти", KEY_E, 0], ["act", "Дія (тюк, зчіпка)", KEY_F, 0],
	["shop", "Магазин", KEY_B, 0], ["map", "Карта", KEY_M, 0],
	["cam_reset", "Камера: стандартно", KEY_R, 0], ["cam_up", "Камера вперед", KEY_I, 0],
	["cam_down", "Камера назад", KEY_K, 0], ["cam_left", "Камера ліворуч", KEY_J, 0],
	["cam_right", "Камера праворуч", KEY_L, 0], ["cam_rot_left", "Обертати ліворуч", KEY_Z, 0],
	["cam_rot_right", "Обертати праворуч", KEY_X, 0],
]
const HINTS = [
	"Підійдіть до трактора й натисніть E (або кнопку СІСТИ), щоб завести двигун.",
	"Під'їдьте заднім ходом до знаряддя й натисніть F, щоб його причепити.",
	"Відкрийте карту клавішею M: можна швидко перенестися в будь-яке село.",
	"Права кнопка миші або один палець обертає камеру, коліщатко чи два пальці наближають.",
	"Куплені будівлі можна поставити будь-де, крім доріг і води.",
	"Ґрунтовими дорогами техніка їде трохи повільніше, ніж асфальтом.",
]
var v = DEF.duplicate()
var keys = {}
var hints = []      # [{text, on}]

func _init():
	for k in KEYS:
		keys[k[0]] = k[2]
	for h in HINTS:
		hints.append({"text": h, "on": true})

func load_file():
	var f = ConfigFile.new()
	if f.load(PATH) != OK:
		if OS.has_feature("mobile"):   # перший запуск на телефоні
			preset(1)
			v.view_dist = 170.0
			v.fps = 30
	else:
		for k in DEF:
			var x = f.get_value("s", k, DEF[k])
			if typeof(x) == typeof(DEF[k]):
				v[k] = x
		for k in keys:
			keys[k] = int(f.get_value("keys", k, keys[k]))
		# старі збережені налаштування заважкі: один раз замінюємо на легкі
		if int(f.get_value("s", "ver", 0)) < 3:
			for k in ["ver", "quality", "shadows", "shadow_dist", "view_dist", "veg", "traffic"]:
				v[k] = DEF[k]
		var h = f.get_value("hints", "list", null)
		if typeof(h) == TYPE_ARRAY:
			hints = h
	apply_keys()

func save_file():
	var f = ConfigFile.new()
	for k in v:
		f.set_value("s", k, v[k])
	for k in keys:
		f.set_value("keys", k, keys[k])
	f.set_value("hints", "list", hints)
	f.save(PATH)

func apply_keys():
	for k in KEYS:
		if not InputMap.has_action(k[0]):
			InputMap.add_action(k[0])
		InputMap.action_erase_events(k[0])
		var list = [keys[k[0]]]
		# стрілки лишаються запасними клавішами руху
		if k[3] != 0 and not k[3] in keys.values():
			list.append(k[3])
		for code in list:
			var e = InputEventKey.new()
			e.scancode = code
			InputMap.action_add_event(k[0], e)

func reset():
	v = DEF.duplicate()
	for k in KEYS:
		keys[k[0]] = k[2]
	apply_keys()

func preset(q: int):
	v.quality = q
	v.shadows = [0, 1, 2, 3][q]
	v.shadow_dist = [60.0, 80.0, 110.0, 160.0][q]
	v.msaa = 0
	v.view_dist = [170.0, 210.0, 260.0, 380.0][q]
	v.veg = [0.3, 0.6, 1.0, 1.0][q]
