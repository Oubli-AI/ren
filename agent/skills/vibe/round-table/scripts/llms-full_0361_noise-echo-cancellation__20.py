import os
from livekit.plugins.ai_coustics import audio_enhancement, Auth, EnhancerModel

audio_enhancement(
    model=EnhancerModel.QUAIL_VF_S,
    auth=Auth.ai_coustics_api(
        license_key=os.environ["AI_COUSTICS_API_KEY"],
    ),
)

