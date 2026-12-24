// Make endpointing more responsive mid-session
session.updateOptions({
    turnHandling: {
        endpointing: {
            mode: 'dynamic',
            alpha: 0.7, // lower = more responsive to recent gaps
            minDelay: 200,
        },
    },
});

