
## LiveKit Portal control handoffs

## Overview

In this tutorial, you add a second operator to the quickstart. The policy keeps sending actions while a simulated human takes control for 10 seconds, then hands control back. The robot's output shows which operator it accepts actions from at each stage.

You don't need hardware or a recorder. The human operator sends fixed joint targets to make its actions easy to recognize.

## Before you start

Complete the [quickstart](https://docs.livekit.io/robotics/integrations/portal/quickstart.md) and keep `portal_token.py`, `robot.py`, and `operator_app.py` in the same directory. Use the same Python environment and LiveKit credentials in each terminal.

Give yourself time to run the handoff: in your local `robot.py`, change `range(FPS * 60)` to `range(FPS * 300)`. In `operator_app.py`, change `await asyncio.sleep(60)` to `await asyncio.sleep(300)`. Both scripts now run for five minutes.

## Start the policy

Run the robot in one terminal:

```bash
python robot.py

```

Run the quickstart operator in a second terminal:

```bash
python operator_app.py

```

This operator is your simulated policy. It connects as `policy-v1`, claims control, and replies to each observation with an action. Wait until the robot prints actions from `policy-v1` before continuing.

## Add a human operator

Save the following as `teleop.py` beside the quickstart files. It connects as `human` and waits for you to press Enter. It then claims control, sends zero-valued joint targets for 10 seconds, and returns control to `policy-v1`.

```python
# teleop.py
import asyncio
import os

from livekit.portal import Operator, OperatorConfig

from portal_token import ROOM, create_token
from robot import FPS, SCHEMA

async def main() -> None:
    cfg = OperatorConfig(ROOM)
    cfg.add_video("cam1")
    cfg.add_state_typed(SCHEMA)
    cfg.add_action_typed(SCHEMA)
    cfg.set_observation_sync(False)

    op = Operator(cfg)
    await op.connect(os.environ["LIVEKIT_URL"], create_token("human"))
    try:
        await asyncio.to_thread(input, "Press Enter to take control for 10 seconds. ")
        await op.set_active_operator("human")
        print("[human] in control")
        try:
            for _ in range(FPS * 10):
                state = op.get_state()
                if state is not None:
                    op.send_action(
                        {"j1": 0.0, "j2": 0.0, "j3": 0.0, "gripper": False, "mode": 0},
                        in_reply_to_ts_us=state.timestamp_us,
                    )
                await asyncio.sleep(1 / FPS)
        finally:
            await op.set_active_operator("policy-v1")
            print("[human] returned control to policy-v1")
    finally:
        await op.disconnect()
        op.close()

if __name__ == "__main__":
    asyncio.run(main())

```

Importing `SCHEMA` from `robot.py` keeps the field definitions identical. The import doesn't start the robot. Observation matching is off here because the human operator uses the latest state directly.

## Run the handoff

In a third terminal, run the human operator:

```bash
python teleop.py

```

Press Enter and watch the robot terminal. Its output changes from `policy-v1` to `human`, then back to `policy-v1` after 10 seconds:

```text
[robot] action from policy-v1: ...
[robot] action from human: {'j1': 0.0, 'j2': 0.0, 'j3': 0.0, 'gripper': False, 'mode': 0}
...
[robot] action from policy-v1: ...

```

The policy keeps receiving observations and sending actions throughout the handoff. The robot accepts only the active operator's actions. You don't need to disconnect or restart either operator to transfer control.

The quickstart robot prints actions rather than applying them to hardware, so its synthetic state keeps changing even while the human sends zeros. To repeat the handoff, run `teleop.py` again while the robot and policy are still running.

## Coordinate more operators

Direct handoffs work for this example because the policy claims control once and the human decides when to take over. When there are multiple operators, competing requests can overwrite each other. Portal doesn't assign priorities to operators.

For more complex rules, use an observer as a supervisor. Operators request control from your supervisor, and it calls `set_active_operator` to apply your rules. For example, it can prefer a human over a policy or allow handoffs only between tasks. For a complete implementation, see [Orchestration](https://github.com/livekit/portal/blob/main/docs/04-arbitration.md#orchestration) in the Portal documentation.

Disconnecting an operator doesn't clear its active identity. Your app must decide where control goes when that operator leaves. Setting the active operator to `None` rejects new actions. It doesn't stop physical hardware. Handle loss of control in your robot code.

## Next steps

To save the policy attempt and human correction, continue with [Recording and datasets](https://docs.livekit.io/robotics/integrations/portal/recording.md).
