shader_type spatial;
render_mode cull_disabled, specular_disabled;
uniform sampler2D tex : hint_albedo;
uniform float sway = 0.05;
uniform float scissor = 0.45;
void vertex() {
	vec3 w = (WORLD_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = clamp(VERTEX.y * 0.25, 0.0, 1.0) * sway;
	VERTEX.x += sin(TIME * 1.4 + w.x * 0.31 + w.z * 0.22) * k;
	VERTEX.z += cos(TIME * 1.1 + w.z * 0.27 + w.y * 0.8) * k * 0.6;
}
void fragment() {
	vec4 t = texture(tex, UV);
	ALBEDO = t.rgb * COLOR.rgb;
	ALPHA = t.a;
	ALPHA_SCISSOR = scissor;
	ROUGHNESS = 0.95;
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
}
void light() {
	float nl = dot(NORMAL, LIGHT);
	float wrap = clamp((nl + 0.55) / 1.55, 0.0, 1.0);
	DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR * ATTENUATION * wrap / 3.14159;
}
