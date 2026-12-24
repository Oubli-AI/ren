from pathlib import Path
from PIL import Image

avatar = lemonslice.AvatarSession(
    agent_image=Image.open(Path(__file__).parent / "avatar.jpg"),
    agent_prompt="Be expressive in your movements and use your hands while talking.",
)

