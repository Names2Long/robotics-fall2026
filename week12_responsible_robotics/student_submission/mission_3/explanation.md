# mission_3 explanations

## scenario_trace

When sensing a nearby person, the policy will limit speeds up to 0.20 m/s and requires 0.80 m of personal space. Visual and audio feedback communicate the robot’s state while movement remains subject to these limits. When confidence falls below 0.75, automatic action is withheld and the robot stops and requests help. If the network or model fails, local fallback also stops the robot and requests human assistance.

## accessibility

Visual feedback lets people read the robot’s state while audio feedback provides information when they can’t see the display. The controls provide an alternative to spoken interaction and the physical stop offers a direct way to interrupt activity. However someone with combined hearing and vision loss may need tactile or braille feedback, which this configuration doesn’t provide. 

## authority

The robot may perform autonomous actions when confidence meets 0.75 and the speed, distance, and other policy checks permit them. A human must confirm consequential actions before execution. People can interrupt operation through the physical stop, and an independent emergency stop provides another stopping mechanism. Uncertainty or system failure triggers stopping and a request for help. This gives the robot routine responsibilities while preserving human authority over consequential decisions and interruptions.

