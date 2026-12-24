export function CustomAudioVisualizer({
  size = 'lg',
  state = 'connecting',
  color = '#000000',
  complexity = 0.5,
  audioTrack,
  className,
  ref,
  ...props
}: CustomVisualizerProps & ComponentProps<'div'>) {
  const { intensity, speed } = useCustomVisualizer(
    state,
    audioTrack as LocalAudioTrack | RemoteAudioTrack | undefined,
  );

  return (
    <CustomShader
      ref={ref}
      color={color}
      speed={speed}
      intensity={intensity}
      complexity={complexity}
      className={cn(CustomVisualizerVariants({ size }), className)}
      {...props}
    />
  );

