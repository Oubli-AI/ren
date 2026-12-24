<ReactShaderToy
  fs={shaderSource}
  uniforms={{
    uColor: { type: '3fv', value: hexToRgb(color) },
    uSpeed: { type: '1f', value: speed },
    uIntensity: { type: '1f', value: intensity },
    uComplexity: { type: '1f', value: complexity },
  }}
/>

