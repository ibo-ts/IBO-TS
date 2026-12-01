Title: Google Play's Target API Level Policy

URL Source: https://support.google.com/googleplay/android-developer/answer/11917020

Final URL: https://support.google.com/googleplay/android-developer/answer/16561298?visit_id=639314817396027104-310681072&rd=1

Markdown Content:
_**Disclaimer:** Policy summaries and Key Considerations are overviews only; always refer to the full policy for compliance. The full policy takes precedence in case of conflict._

![Image 1](https://lh3.googleusercontent.com/BPsAL28eke0gFbFJduiZupJyY6uR5X7_JHR_3vev1cApatT5KLrReyskdlNZXRGFsg=w60-h60)**Policy Summary**

Apps must target a recent Android API level to provide users with security and performance improvements. For new apps and app updates, you _must_ target an API level within one year of the latest major Android release; otherwise, Google Play will prevent your new app or app update submission. Existing apps that are not updated need to target an API level within two years of the latest major Android release to be visible to new users on newer Android versions. For exact timelines and exceptions, please refer to the [Help Center](https://support.google.com/googleplay/android-developer/answer/11926878) article.

![Image 2](https://lh3.googleusercontent.com/hnJIMKQ0lyssVbehdx4OCpjLHPBYy94NeG4dD-xZ40osbCjM8Lt3zS4P5JvA5Xsqig=w30-h34)**Full Policy**

To provide users with a safe and secure experience, Google Play requires the following target API levels for **all apps**:

**New apps and app updates MUST**target an Android API level within one year of the latest major Android version release. New apps and app updates that fail to meet this requirement will be prevented from app submission in Play Console.

**Existing Google Play apps that are not updated**and that do not target an API level within two years of the latest major Android version release, will not be available to new users with devices running newer versions of Android OS.Users who have previously installed the app from Google Play will continue to be able to discover, re-install, and use the app on any Android OS version that the app supports.

For technical advice on how to meet the target API level requirement, please consult the [migration guide](https://developer.android.com/distribute/best-practices/develop/target-sdk.html).

For exact timelines and exceptions, please refer to this [Help Center article](https://support.google.com/googleplay/android-developer/answer/11926878).

![Image 3](https://lh3.googleusercontent.com/IfJhh8qlFSuw1U7A2DSeKi0B3jBYMC5fU0pGMUG40oyCU3urkOu4yGg0D24TkbUvwRk=w40)**Key Considerations**

**Do****Don't**
Target an Android API level within one year of the latest major Android release if you are submitting a new app or app update to Google Play.Don't ignore target API level requirements; non-compliance blocks new apps and app updates submission to Google Play and discoverability for new users with devices targeting newer Android versions, if the app is existing on Google Play.
Ensure your existing app targets an Android API level within 2 years of the latest major Android release to stay discoverable to users on newer Android OS versions.Don't delay updating your app's target API level; Start the migration process at least 3 months before the deadline to give yourself enough time to test for and address any compatibility issues.
Request target API level extensions through Play Console.

## Was this helpful?

How can we improve it?
