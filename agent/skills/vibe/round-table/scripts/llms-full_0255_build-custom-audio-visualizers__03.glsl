void mainImage(out vec4 fragColor, in vec2 fragCoord) {
  // Transform fragment coordinates to UV space (0-1)
  vec2 uv = fragCoord / iResolution.xy;
  
  // Center the coordinates (-0.5 to 0.5)
  vec2 pos = uv - 0.5;
  
  // Your shader code here
  
  // Output final color with alpha
  fragColor = vec4(color, alpha);
}

