extends Reference
# Накопичує багато копій моделей з одним матеріалом в один меш (одна команда малювання).
# У GLES2 MultiMesh малює кожну копію окремою командою, тому рослинність і дерева об'єднуємо.
var mat = ""
var v = PoolVector3Array()
var n = PoolVector3Array()
var c = PoolColorArray()
var u = PoolVector2Array()
var u2 = PoolVector2Array()
var t = PoolRealArray()

# усі перетворення виконуються всередині рушія (без циклу по вершинах у GDScript)
func add(src: Dictionary, xf: Transform, rot: Transform, scale: float, tangents):
	v.append_array(xf.xform(src.v))
	n.append_array(rot.xform(src.n))
	c.append_array(src.c)
	u.append_array(src.u)
	if src.has("h"):
		# листя: висота всередині моделі та масштаб копії, потрібні для гойдання вітром
		u2.append_array(Transform2D(Vector2(1, 0), Vector2(0, scale), Vector2.ZERO).xform(src.h))
	if tangents != null:
		t.append_array(tangents)

func size() -> int:
	return v.size()

func mesh(material: Material) -> ArrayMesh:
	var a = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = n
	a[Mesh.ARRAY_COLOR] = c
	a[Mesh.ARRAY_TEX_UV] = u
	if u2.size() > 0:
		a[Mesh.ARRAY_TEX_UV2] = u2
	if t.size() > 0:
		a[Mesh.ARRAY_TANGENT] = t
	var m = ArrayMesh.new()
	var flags = Mesh.ARRAY_COMPRESS_NORMAL | Mesh.ARRAY_COMPRESS_TANGENT | Mesh.ARRAY_COMPRESS_COLOR
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], flags)
	m.surface_set_material(0, material)
	return m
