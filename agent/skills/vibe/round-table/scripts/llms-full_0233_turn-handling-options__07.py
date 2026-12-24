# Make endpointing more responsive mid-session
session.update_options(
    endpointing_opts={
        "mode": "dynamic",
        "alpha": 0.7,  # lower = more responsive to recent gaps
        "min_delay": 0.2,
    },
)

