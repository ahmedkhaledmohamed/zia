# Source history and migration

The backend repository is retained as the monorepo base so its issues, pull requests, release records and commit history remain attached to the product. iOS and Android are imported with non-squashed Git subtrees. The migration PR must use a merge commit to retain those imported history graphs.

| Component | Source repository | Imported revision | Destination |
| --- | --- | --- | --- |
| Backend | `ahmedkhaledmohamed/parenting-assistant-platform` | `fc8e06533900e9d9640d25cfb06c57f381093fce` | `backend/` |
| iOS | `ahmedkhaledmohamed/parenting-assistant-ios` | `9efd58b8af69f45905a80c7bcbeb3f9239f4d1b6` | `apps/ios/` |
| Android | `ahmedkhaledmohamed/parenting-assistant-android` | `e5b99b89a898830c71e5257adcc57e273dc646de` | `apps/android/` |

The active Android source is the personal repository; the separate organization Android repository was empty and is not imported. Business prompts and legacy applications remain separately preserved. Source repositories are archived only after migration verification; they are not deleted.

The Vercel project keeps its existing identity, environment and production domain. Its Git link follows the product repository, and its build root becomes `backend`. A replacement must pass runtime health and public configuration checks after deployment. Existing iOS bundle identifiers, Android application IDs and signing configurations remain unchanged.
