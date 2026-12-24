useEffect(() => {
  switch (state) {
    case 'idle':
    case 'disconnected':
      animateIntensity(0.3, transition);
      animateSpeed(1, { duration: 0 });
      return;

    case 'listening':
      // Gentle pulsing
      animateIntensity([0.5, 0.8], pulseTransition);
      animateSpeed(2.5, { duration: 0 });
      return;

    case 'thinking':
    case 'connecting':
      // Rapid pulsing
      animateIntensity([0.25, 0.5], pulseTransition);
      animateSpeed(4.0, { duration: 0 });
      return;

    case 'speaking':
      // Fast animation
      animateSpeed(2.5, { duration: 0 });
      return;
  }
}, [state, animateIntensity, animateSpeed]);

