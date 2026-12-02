# mission_1 explanations

## necessity

The selected event features because the robot only needs information relevant to whether or not someone may need assistance. This limits collection to the task while preserving useful detection. I deliberately excluded continuous video, cropped person images, stored raw video, and identifying information in logs. Processing stays local, and assistance requires the persons consent.

## lifecycle

When the robot observes a need for assistance, it processes the sensor input locally and extracts relevant event features. The raw video is never stored. Identifiers are removed from event logs, and access is restricted by role. With retention set to zero hours, event records have no ongoing retention period. While user accessible deletion is also enabled.

## tradeoff

My configuration passed all eight requirements with a task utility of 0.84 and a privacy risk score of 1. Utility remains above the required 0.80 while collecting limited information and storing no raw video. However, these checks do not establish whether or not people actually understand the consent request. Someone could agree without understanding how their information will be processed.
