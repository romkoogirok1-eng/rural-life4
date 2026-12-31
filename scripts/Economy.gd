extends Reference
# Гроші, придбане майно, збереження гри
signal changed
const PATH = "user://save.json"
const START = 500000
var money = START
var owned = []       # [{id, x, z, r}]
var state = {}       # положення гравця та стартового трактора

func load_file():
	var f = File.new()
	if f.open(PATH, File.READ) != OK:
		return
	var res = JSON.parse(f.get_as_text())
	f.close()
	if res.error != OK or typeof(res.result) != TYPE_DICTIONARY:
		return
	var d = res.result
	money = int(max(0, d.get("money", START)))
	owned = d.get("owned", [])
	state = d.get("state", {})

func save_file():
	var f = File.new()
	if f.open(PATH, File.WRITE) != OK:
		return
	f.store_string(JSON.print({"money": money, "owned": owned, "state": state}))
	f.close()

func can_buy(item) -> bool:
	return money >= int(item.price)

func buy(item, x: float, z: float, r: float) -> int:
	# повертає індекс покупки або -1, якщо грошей не вистачає
	if not can_buy(item):
		return -1
	money -= int(item.price)
	owned.append({"id": item.id, "x": x, "z": z, "r": r})
	save_file()
	emit_signal("changed")
	return owned.size() - 1

func reset():
	money = START
	owned = []
	state = {}
	save_file()
	emit_signal("changed")

static func format(n: int) -> String:
	var s = str(abs(n))
	var out = ""
	while s.length() > 3:
		out = " " + s.substr(s.length() - 3) + out
		s = s.substr(0, s.length() - 3)
	return s + out + " ₴"
