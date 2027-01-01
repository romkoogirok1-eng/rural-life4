extends Reference
# Матеріали, шейдери та завантаження моделей (.bin з gen/build_models.py)

static func cache() -> Dictionary:
	if not Engine.has_meta("rl_assets"):
		Engine.set_meta("rl_assets", {"mat": {}, "model": {}, "raw": {}, "bmat": {}})
	return Engine.get_meta("rl_assets")

static func tex(name):
	return load("res://assets/tex/%s.png" % name)

static func material(name) -> Material:
	var c = cache().mat
	if c.has(name):
		return c[name]
	var m
	if name.begins_with("leaf_") or name.begins_with("card_"):
		m = ShaderMaterial.new()
		m.shader = load("res://shaders/foliage.shader")
		var t = name if name.begins_with("leaf_") else name.substr(5)
		m.set_shader_param("tex", tex(t))
		if name.begins_with("card_"):
			m.set_shader_param("sway", 0.12)
	elif name == "terrain":
		m = ShaderMaterial.new()
		m.shader = load("res://shaders/terrain.shader")
		for k in ["grass", "forest", "dirt", "gravel", "sand"]:
			m.set_shader_param(k, tex(k))
	elif name == "water":
		m = ShaderMaterial.new()
		m.shader = load("res://shaders/water.shader")
		m.set_shader_param("waves", tex("water_n"))
	elif name.begins_with("gnd_"):
		# [текстура, колії, трава посередині, рваність, масштаб]
		var d = {"gnd_asphalt": ["asphalt", 0.05, 0.0, 0.015, 0.25], "gnd_gravel": ["gravel", 0.15, 0.15, 0.08, 0.2],
			"gnd_dirt": ["dirt", 0.25, 0.6, 0.14, 0.22], "gnd_shoulder": ["gravel", 0.0, 0.0, 0.12, 0.33],
			"gnd_path": ["dirt", 0.0, 0.0, 0.35, 0.4], "gnd_soil": ["soil", 0.0, 0.0, 0.25, 0.2],
			"gnd_stubble": ["stubble", 0.0, 0.0, 0.25, 0.2], "gnd_crop": ["grass", 0.0, 0.0, 0.3, 0.3]}[name]
		m = ShaderMaterial.new()
		m.shader = load("res://shaders/ground.shader")
		m.set_shader_param("tex", tex(d[0]))
		m.set_shader_param("edge", tex("forest"))
		m.set_shader_param("verge", tex("grass"))
		m.set_shader_param("rut", d[1])
		m.set_shader_param("middle", d[2])
		m.set_shader_param("ragged", d[3])
		m.set_shader_param("scale", d[4])
	else:
		m = SpatialMaterial.new()
		m.vertex_color_use_as_albedo = true
		m.roughness = 0.9
		var textured = ["plaster", "brick", "planks", "logs", "tiles", "metal", "thatch", "stone", "bark", "birch"]
		if name in textured:
			m.albedo_texture = tex(name)
			if name == "metal":
				m.metallic = 0.3
				m.roughness = 0.45
		elif name == "paint":
			m.roughness = 0.42
			m.metallic = 0.12
		elif name == "chrome":
			m.metallic = 0.75
			m.roughness = 0.28
		elif name == "glass":
			m.flags_transparent = true
			m.metallic = 0.6
			m.roughness = 0.05
		elif name == "lamp":
			m.emission_enabled = true
			m.emission = Color(0.9, 0.8, 0.5)
			m.emission_energy = 0.4
	c[name] = m
	return m

static func arrays_mesh(mesh: ArrayMesh, s: Dictionary, mat_name: String):
	var a = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = s.v
	a[Mesh.ARRAY_NORMAL] = s.n
	if s.has("t"):
		a[Mesh.ARRAY_TANGENT] = s.t
	a[Mesh.ARRAY_COLOR] = s.c
	a[Mesh.ARRAY_TEX_UV] = s.u
	if s.has("u2"):
		a[Mesh.ARRAY_TEX_UV2] = s.u2
	if s.has("i"):
		a[Mesh.ARRAY_INDEX] = s.i
	var flags = Mesh.ARRAY_COMPRESS_NORMAL | Mesh.ARRAY_COMPRESS_TANGENT | Mesh.ARRAY_COMPRESS_COLOR
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], flags)
	mesh.surface_set_material(mesh.get_surface_count() - 1, material(mat_name))

static func read_bin(path):
	var f = File.new()
	if f.open(path, File.READ) != OK:
		push_error("Немає файлу " + path)
		return null
	var v = bytes2var(f.get_buffer(f.get_len()))
	f.close()
	return v

static func merge_surfaces(list: Array) -> Array:
	var by = {}
	var out = []
	for s in list:
		if s.v.size() == 0:
			continue
		if s.has("i") or s.has("u2"):
			out.append(s)
			continue
		if not by.has(s.m):
			by[s.m] = {"m": s.m, "v": PoolVector3Array(), "n": PoolVector3Array(), "c": PoolColorArray(), "u": PoolVector2Array()}
		var d = by[s.m]
		var v = d.v
		v.append_array(s.v)
		d.v = v
		var n = d.n
		n.append_array(s.n)
		d.n = n
		var c = d.c
		c.append_array(s.c)
		d.c = c
		var u = d.u
		u.append_array(s.u)
		d.u = u
	return out + by.values()

static func model(name) -> Dictionary:
	var c = cache().model
	if c.has(name):
		return c[name]
	var d = read_bin("res://assets/models/%s.bin" % name)
	var parts = []
	for p in d.parts:
		var mesh = ArrayMesh.new()
		# поверхні з одним матеріалом об'єднуємо: менше команд малювання
		for s in merge_surfaces(p.surf):
			arrays_mesh(mesh, s, s.m)
		parts.append({"name": p.name, "pos": Vector3(p.pos[0], p.pos[1], p.pos[2]), "mesh": mesh})
	var lo = Vector3(d.lo[0], d.lo[1], d.lo[2])
	var hi = Vector3(d.hi[0], d.hi[1], d.hi[2])
	var r = {"parts": parts, "lo": lo, "hi": hi, "col": d.col}
	c[name] = r
	return r

static func spawn(name, parent = null) -> Spatial:
	var root = Spatial.new()
	var d = model(name)
	for p in d.parts:
		if p.mesh.get_surface_count() == 0:
			continue
		var mi = MeshInstance.new()
		mi.name = p.name
		mi.mesh = p.mesh
		mi.translation = p.pos
		root.add_child(mi)
	if parent:
		parent.add_child(root)
	return root

static func add_colliders(body: CollisionObject, name: String):
	for c in model(name).col:
		var s = CollisionShape.new()
		var b = BoxShape.new()
		b.extents = Vector3(c[3], c[4], c[5]) * 0.5
		s.shape = b
		s.translation = Vector3(c[0], c[1], c[2])
		body.add_child(s)

# сирі дані моделі для об'єднання копій (Batch.gd)
static func raw(name) -> Array:
	var c = cache().raw
	if c.has(name):
		return c[name]
	var out = []
	for p in read_bin("res://assets/models/%s.bin" % name).parts:
		for s in p.surf:
			if s.v.size() == 0:
				continue
			var pos = Vector3(p.pos[0], p.pos[1], p.pos[2])
			var verts = s.v if pos == Vector3.ZERO else Transform(Basis(), pos).xform(s.v)
			var r = {"m": s.m, "v": verts, "n": s.n, "c": s.c, "u": s.u, "tq": {}}
			if s.m.begins_with("leaf_") or s.m.begins_with("card_"):
				var h = PoolVector2Array()
				h.resize(s.v.size())
				for i in s.v.size():
					h[i] = Vector2(s.v[i].y, 1.0)
				r["h"] = h
			out.append(r)
	c[name] = out
	return out

# дотичні (для normal map), повернуті на один із 64 кутів; результат кешується
static func tangents(src: Dictionary, yaw: float):
	if not src.has("t"):
		return null
	var q = int(round(wrapf(yaw, 0.0, TAU) / TAU * 64.0)) % 64
	if not src.tq.has(q):
		var b = Basis(Vector3.UP, q * TAU / 64.0)
		var t = src.t      # копія
		for i in range(0, t.size(), 4):
			var d = b.xform(Vector3(t[i], t[i + 1], t[i + 2]))
			t[i] = d.x
			t[i + 1] = d.y
			t[i + 2] = d.z
		src.tq[q] = t
	return src.tq[q]

static func batch_material(name) -> Material:
	if not (name.begins_with("leaf_") or name.begins_with("card_")):
		return material(name)
	var c = cache().bmat
	if not c.has(name):
		var m = material(name).duplicate()
		m.shader = load("res://shaders/foliage_batch.shader")
		# duplicate() не завжди переносить параметри шейдера, задаємо явно
		m.set_shader_param("tex", material(name).get_shader_param("tex"))
		var sway = material(name).get_shader_param("sway")
		if sway != null:
			m.set_shader_param("sway", sway)
		c[name] = m
	return c[name]
