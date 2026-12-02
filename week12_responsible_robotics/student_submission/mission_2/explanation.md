# mission_2 explanations

## diagnosis

Before intervention, the well lit group had a true positive rate of 1 and a false positive rate of 0. While Low light and mobility aid present conditions each detected only half of the people needing assistance, with no false positives. Darker scenes also detected half but had a false positive rate of 0.25. Missed detections could leave someone without assistance, while false positives could trigger unwanted interruptions.

## intervention

I selected the alternate sensor with a threshold of 0.55 and an abstention margin of 0.08. The simulated sensor changes the evidence available for detection, while uncertain cases go to human review. Changing the threshold alone trades missed detections against false alarms without improving the underlying evidence. This design assumes the alternate sensor provides useful information and that the simulated reviewer correctly resolves every referred case.

## tradeoffs

The true positive rate gap fell from 0.5 to 0, and every group reached a true positive rate of 1 with no false positives. Automated coverage ranged from 62.5% in darker scenes to 87.5% in the well lit and mobility aid present conditions. Human review handled 21.9% of samples. People benefit from fewer missed requests, but reviewers carry extra work and referred users may wait longer. These results depend on only 32 samples and a reviewer assumed to be perfectly accurate.
