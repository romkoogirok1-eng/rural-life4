shader_type spatial;
render_mode specular_disabled;
uniform sampler2D grass : hint_albedo;
uniform sampler2D forest : hint_albedo;
uniform sampler2D dirt : hint_albedo;
uniform sampler2D gravel : hint_albedo;
uniform sampler2D sand : hint_albedo;
varying vec2 wp;
void vertex() {
	wp = VERTEX.xz;
}
void fragment() {
	vec3 g = texture(grass, wp * 0.23).rgb;
	vec3 big = texture(grass, wp * 0.0173).rgb;
	float macro = texture(forest, wp * 0.0061).g * 3.2;
	g = mix(g, g * big * 2.6, 0.55);
	g = mix(g, g * vec3(1.28, 1.10, 0.72), clamp((macro - 0.9) * 2.2, 0.0, 1.0));
	vec4 w = COLOR;
	float n = (big.g - 0.38) * 2.2;
	vec3 c = g;
	c = mix(c, texture(forest, wp * 0.2).rgb, smoothstep(0.3, 0.7, w.r + n * w.r));
	c = mix(c, texture(dirt, wp * 0.21).rgb, smoothstep(0.3, 0.7, w.g + n * 0.8 * w.g));
	c = mix(c, texture(gravel, wp * 0.3).rgb, smoothstep(0.35, 0.65, w.b + n * 0.5 * w.b));
	c = mix(c, texture(sand, wp * 0.18).rgb, smoothstep(0.3, 0.7, w.a + n * 0.5 * w.a));
	c = mix(c, vec3(dot(c, vec3(0.3, 0.55, 0.15))), 0.14) * 0.96;
	ALBEDO = c * vec3(UV2.x, UV2.x, UV2.x * UV2.y);
	ROUGHNESS = 1.0;
}
