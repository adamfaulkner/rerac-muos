@group(0) @binding(0) var pixels: texture_2d<u32>;

struct Vertex {
    @builtin(position) position: vec4<f32>,
    @location(0) uv: vec2<f32>,
}

@vertex fn vertex(@builtin(vertex_index) index: u32) -> Vertex {
    let positions = array<vec2<f32>, 3>(vec2(-1., -1.), vec2(3., -1.), vec2(-1., 3.));
    let position = positions[index];
    var output: Vertex;
    output.position = vec4(position, 0., 1.);
    output.uv = position * vec2(0.5, -0.5) + vec2(0.5);
    return output;
}

@fragment fn fragment(input: Vertex) -> @location(0) vec4<f32> {
    let coordinate = clamp(vec2<i32>(input.uv * 2.), vec2(0), vec2(1));
    return vec4<f32>(textureLoad(pixels, coordinate, 0)) / 255.;
}
