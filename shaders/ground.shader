shader_type spatial;
render_mode specular_disabled, depth_draw_always;
// дороги та поля: рвані природні краї, колії
uniform sampler2D tex : hint_albedo;
uniform sampler2D edge : hint_albedo;
uniform sampler2D verge : hint_albedo;
uniform float rut = 0.0;
uniform float middle = 0.0;
uniform float ragged = 0.3;
uniform float scale = 0.2;
varying vec2 wp;
void vertex() {
	wp = VERTEX.xz;
}
void fragment() {
	float n = texture(edge, wp * 0.11).g;
	float n2 = texture(edge, wp * 0.47).g;
	vec3 c = texture(tex, mix(wp, UV2, step(0.001, abs(UV2.x) + abs(UV2.y))) * scale).rgb;
	float e = COLOR.a + ((n - 0.4) * 3.0 + (n2 - 0.4) * 1.5) * ragged;
	float x = UV.x;
	if (rut > 0.0) {
		float a = exp(-pow((abs(x) - 0.48 + (n - 0.4) * 0.25) * 7.0, 2.0));
		c *= 1.0 - a * rut;
		c *= 1.0 + 0.16 * exp(-pow((abs(x) - 0.8) * 9.0, 2.0));
	}
	if (middle > 0.0) {
		float m = smoothstep(0.24, 0.06, abs(x) + (n2 - 0.4) * 0.6);
		c = mix(c, texture(verge, wp * 0.23).rgb, m * middle * smoothstep(0.3, 0.45, n));
	}
	ALBEDO = c * COLOR.rgb * (0.82 + n * 0.45);
	ALPHA = clamp(e, 0.0, 1.0);
	ALPHA_SCISSOR = 0.5;
	ROUGHNESS = 0.95;
}
