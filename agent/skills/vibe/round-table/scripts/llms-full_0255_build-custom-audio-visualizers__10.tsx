useEffect(() => {
  if (state === 'speaking' && volume > 0) {
    // Use duration: 0 for instant updates
    animateIntensity(0.3 + 0.7 * volume, { duration: 0 });
  }
}, [state, volume, animateIntensity]);

