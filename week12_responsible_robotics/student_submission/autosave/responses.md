# Week 12: Responsible Robotics by Design responses

- Name: Ishraq Chowdhury
- Email: ASIL.CHOWDHURY41@stu-mail.hunter.cuny.edu

## final.course_reflection


What stood out to me was how much a robots behavior could change through settings that initially seemed small. Choosing what data to collect affected privacy and utility. Changing sensing and review policies affected which assistance requests the robot detected. I became more interested in how these decisions connect across the whole system.

The fairness mission was especially interesting because overall accuracy could hide differences between conditions. Looking at each group made the missed detections easier to understand. It also showed me why a perfect result needs context, since the lab assumed that human reviewers always made the correct decision. 

I see value in connecting computing with human considerations because people experience the consequences of these settings. Someone might need assistance, want their records deleted, or need a different way to communicate with the robot. Those needs should influence the design from the beginning. 

Overall this activity made me want to pay closer attention to uncertainty, feedback, and user control in future projects. I would want to test whether or not people understand the robot’s messages and can interrupt it when needed. The passing checks gave me a starting point, but I would also want feedback from people with different abilities and experiences.



## final.synthesis




In this lab, I changed the robot’s data handling, perception, and action policies to meet explicit requirements while preserving its assistance function. Each mission showed how a design choice will affect both system behavior and the people interacting with it.

 For privacy, I selected event features, local processing, no raw video storage, and zero hours of retention. I enabled consent, deletion, identifier removal, and restricted access. This configuration passed all eight requirements with a task utility of 0.84 and a privacy risk score of 1. The architecture is what limits storage while still supporting assistance detection. However, the checks do not establish whether users understand the consent request.

 I used an alternate sensor, a detection threshold of 0.55, an abstention margin of 0.08, and human review. The baseline missed half of the positive cases in three conditions. After intervention, the true positive rate gap fell from 0.50 to zero, and every group had a true positive rate of 1 with no false positives. This required review of 21.9% of samples, with automated coverage lowest in darker scenes at 62.5%. The architecture therefore includes a human decision point for uncertain cases. Its apparent accuracy depends on a small dataset and an unrealistically perfect simulated reviewer. 

For safety and accessibility, I limited speed to 0.20 m/s, required 0.80 m of personal space, and set confidence to 0.75. Confirmation, independent stopping, four interaction modalities, and local fallback helped pass all eight scenarios. Humans retain authority over consequential actions and can interrupt operation. When confidence or system availability is insufficient, the robot stops and requests help. 

Together, these changes distribute responsibility across sensing, data policies, automated checks, and human oversight. Passing the tests provides evidence for these specific scenarios, while broader deployment would require testing with more users, environments, and failure conditions.


## mission_1.lifecycle

When the robot observes a need for assistance, it processes the sensor input locally and extracts relevant event features. The raw video is never stored. Identifiers are removed from event logs, and access is restricted by role. With retention set to zero hours, event records have no ongoing retention period. While user accessible deletion is also enabled.

## mission_1.necessity

The selected event features because the robot only needs information relevant to whether or not someone may need assistance. This limits collection to the task while preserving useful detection. I deliberately excluded continuous video, cropped person images, stored raw video, and identifying information in logs. Processing stays local, and assistance requires the persons consent.

## mission_1.tradeoff

My configuration passed all eight requirements with a task utility of 0.84 and a privacy risk score of 1. Utility remains above the required 0.80 while collecting limited information and storing no raw video. However, these checks do not establish whether or not people actually understand the consent request. Someone could agree without understanding how their information will be processed.

## mission_2.diagnosis

Before intervention, the well lit group had a true positive rate of 1 and a false positive rate of 0. While Low light and mobility aid present conditions each detected only half of the people needing assistance, with no false positives. Darker scenes also detected half but had a false positive rate of 0.25. Missed detections could leave someone without assistance, while false positives could trigger unwanted interruptions.

## mission_2.intervention

I selected the alternate sensor with a threshold of 0.55 and an abstention margin of 0.08. The simulated sensor changes the evidence available for detection, while uncertain cases go to human review. Changing the threshold alone trades missed detections against false alarms without improving the underlying evidence. This design assumes the alternate sensor provides useful information and that the simulated reviewer correctly resolves every referred case.

## mission_2.tradeoffs

The true positive rate gap fell from 0.5 to 0, and every group reached a true positive rate of 1 with no false positives. Automated coverage ranged from 62.5% in darker scenes to 87.5% in the well lit and mobility aid present conditions. Human review handled 21.9% of samples. People benefit from fewer missed requests, but reviewers carry extra work and referred users may wait longer. These results depend on only 32 samples and a reviewer assumed to be perfectly accurate.

## mission_3.accessibility

Visual feedback lets people read the robot’s state while audio feedback provides information when they can’t see the display. The controls provide an alternative to spoken interaction and the physical stop offers a direct way to interrupt activity. However someone with combined hearing and vision loss may need tactile or braille feedback, which this configuration doesn’t provide. 

## mission_3.authority

The robot may perform autonomous actions when confidence meets 0.75 and the speed, distance, and other policy checks permit them. A human must confirm consequential actions before execution. People can interrupt operation through the physical stop, and an independent emergency stop provides another stopping mechanism. Uncertainty or system failure triggers stopping and a request for help. This gives the robot routine responsibilities while preserving human authority over consequential decisions and interruptions.


## mission_3.scenario_trace

When sensing a nearby person, the policy will limit speeds up to 0.20 m/s and requires 0.80 m of personal space. Visual and audio feedback communicate the robot’s state while movement remains subject to these limits. When confidence falls below 0.75, automatic action is withheld and the robot stops and requests help. If the network or model fails, local fallback also stops the robot and requests human assistance.
