extends Node
# Звуки двигуна, шин, природи та інтерфейсу
var cfg
var players = {}
var one = {}
var mode = "off"      # off / starting / on / stopping
var timer = 0.0
var river_timer = 0.0
var near_water = 0.0
var engine_id = ""   # чий набір записів двигуна зараз звучить

func stream(name, loop):
	var s = load("res://assets/audio/%s.wav" % name)
	if loop:
		s = s.duplicate()
		s.loop_mode = AudioStreamSample.LOOP_FORWARD
		s.loop_begin = 0
		s.loop_end = int(s.get_length() * s.mix_rate) - 1
	return s

func add(name, bus, loop = true):
	var p = AudioStreamPlayer.new()
	p.stream = stream(name, loop)
	p.bus = bus
	p.volume_db = -80
	add_child(p)
	if loop:
		p.play()
	players[name] = p
	return p

func _ready():
	for b in ["Engine", "Ambient", "Effects"]:
		if AudioServer.get_bus_index(b) < 0:
			AudioServer.add_bus()
			var i = AudioServer.bus_count - 1
			AudioServer.set_bus_name(i, b)
			AudioServer.set_bus_send(i, "Master")
	for n in ["engine_idle", "engine_mid", "engine_high"]:
		add(n, "Engine")
	for n in ["tire_gravel", "tire_asphalt", "tire_grass"]:
		add(n, "Effects")
	for n in ["wind", "birds", "crickets", "river"]:
		add(n, "Ambient")
	for n in ["engine_start", "engine_stop"]:
		add(n, "Engine", false).volume_db = -3
	for n in ["ui_click", "ui_buy", "ui_error", "hitch"]:
		add(n, "Effects", false).volume_db = -4
	apply()

func apply():
	for p in [["Master", "vol_master"], ["Engine", "vol_engine"], ["Ambient", "vol_ambient"], ["Effects", "vol_effects"]]:
		var i = AudioServer.get_bus_index(p[0])
		var v = cfg.v[p[1]]
		AudioServer.set_bus_mute(i, v <= 0.001)
		AudioServer.set_bus_volume_db(i, linear2db(max(v, 0.001)))

func play(name):
	players[name].play()

func engine_start():
	mode = "starting"
	timer = 1.35
	players.engine_stop.stop()
	players.engine_start.play()

func engine_stop():
	mode = "stopping"
	timer = 1.1
	players.engine_start.stop()
	players.engine_stop.play()

func vol(name, lin, delta, rate = 10.0):
	var p = players[name]
	var cur = db2linear(p.volume_db)
	p.volume_db = linear2db(max(0.0001, lerp(cur, lin, min(1.0, rate * delta))))

# власні записи трактора: assets/audio/tractors/<id>_idle.wav, _mid.wav, _high.wav
# якщо файлу немає, лишається загальний звук
func use_engine(id: String):
	if id == engine_id:
		return
	engine_id = id
	for part in ["idle", "mid", "high"]:
		var name = "engine_" + part
		var own = "tractors/%s_%s" % [id, part]
		var p = players[name]
		p.stream = stream(own if ResourceLoader.exists("res://assets/audio/%s.wav" % own) else name, true)
		p.play()

func update(delta, vehicle, surface: int, water_close: float):
	timer -= delta
	if mode == "starting" and timer <= 0:
		mode = "on"
	elif mode == "stopping" and timer <= 0:
		mode = "off"
	var rpm = 800.0
	var load_v = 0.0
	var speed = 0.0
	if vehicle:
		use_engine(vehicle.id)
		rpm = max(vehicle.rpm, 500.0)
		load_v = vehicle.throttle
		speed = abs(vehicle.speed)
	# три записи двигуна плавно змішуються, а висота тону йде за обертами
	var on = 1.0 if mode == "on" else 0.0
	if mode == "starting" and timer < 0.3:
		on = 1.0 - timer / 0.3
	var w_idle = clamp((1300.0 - rpm) / 450.0, 0.0, 1.0)
	var w_high = clamp((rpm - 1450.0) / 500.0, 0.0, 1.0)
	var w_mid = clamp(1.0 - w_idle - w_high, 0.0, 1.0)
	var gain = on * (0.55 + load_v * 0.45)
	for d in [["engine_idle", w_idle, 800.0], ["engine_mid", w_mid, 1400.0], ["engine_high", w_high, 2100.0]]:
		vol(d[0], sqrt(d[1]) * gain, delta)
		players[d[0]].pitch_scale = clamp(rpm / d[2], 0.6, 1.6)
	var roll = clamp(speed / 7.0, 0.0, 1.0)
	var kind = "tire_asphalt" if surface == 1 else ("tire_gravel" if surface == 2 or surface == 3 else "tire_grass")
	for n in ["tire_gravel", "tire_asphalt", "tire_grass"]:
		vol(n, roll * 0.8 if n == kind else 0.0, delta, 6.0)
		players[n].pitch_scale = 0.75 + clamp(speed / 14.0, 0.0, 1.0) * 0.5
	var quiet = 1.0 - on * 0.4
	vol("wind", 0.6 * quiet, delta, 1.0)
	vol("birds", 0.7 * quiet * (1.0 - near_water * 0.3), delta, 1.0)
	vol("crickets", 0.3 * quiet, delta, 1.0)
	near_water = water_close
	vol("river", water_close, delta, 2.0)
