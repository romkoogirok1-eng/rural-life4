shader_type spatial;
render_mode cull_disabled, depth_draw_always;
uniform sampler2D waves : hint_normal;
void fragment() {
	vec2 w = (CAMERA_MATRIX * vec4(VERTEX, 1.0)).xz;
	vec3 a = texture(waves, w * 0.061 + vec2(TIME * 0.018, TIME * 0.011)).rgb;
	vec3 b = texture(waves, w * 0.143 - vec2(TIME * 0.022, -TIME * 0.017)).rgb;
	NORMALMAP = (a + b) * 0.5;
	NORMALMAP_DEPTH = 0.7;
	float depth = COLOR.r;
	float fres = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 3.0);
	vec3 col = mix(vec3(0.11, 0.19, 0.13), vec3(0.015, 0.085, 0.12), depth);
	col = mix(col, vec3(0.16, 0.30, 0.44), clamp(fres * 0.7 + (a.r + b.g - 1.0) * 0.22, 0.0, 1.0));
	ALBEDO = col;
	METALLIC = 0.0;
	SPECULAR = 0.1;
	ROUGHNESS = 0.3;
	ALPHA = mix(0.72, 0.95, clamp(depth + fres, 0.0, 1.0));
}
