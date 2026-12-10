# Daily testing for the UP (Rojgar Mitra) bots

A short guide for whoever owns the UP helpline bots day to day. It explains what runs every day,
what the email means, and how to run the whole thing from your own side.

## What it does

Every morning a test caller (an AI playing a job seeker or an employer) rings the UP helpline number,
exactly as a real caller would. It makes four calls:

| Test call | What we check |
|---|---|
| Job seeker calls in | Front desk sends them to the job-seeker bot; profile looked up; no job applied |
| Employer posting a vacancy, PIN in two pieces | Front desk sends them to the employer bot; PIN joined; details read back; post attempted |
| Employer who gives the business name first | Business name not asked again; PIN still asked |
| Returning job seeker with a new salary | Profile found; no job applied |

Each call is checked automatically and one email goes out with the result per call, the call id, and
a link to the recording. Any job post a test call creates is removed straight after the run, so no
test vacancy stays visible to real job seekers. The test persona never applies to a real job.

**Known limit.** The test caller always rings from the same number, and that number already has a job
seeker profile on the UP job board. So no test can play a brand-new caller, and the job board may refuse
an employer post from it (it does not allow a job post from a number that is also a seeker). Testing
those two paths needs a second test number with no profile on it.

**Where it runs:** GitHub Actions in the Prompt Tuner repository (`.github/workflows/regression.yml`,
job `up`). It runs in the cloud, so nobody's laptop needs to be on. Scheduled for about 07:00 IST;
GitHub can start scheduled runs late, so treat it as "each morning".

## Reading the email

- **Passed**: every check on that call passed.
- **Problem found**: at least one check failed. The line under it says which. Open the recording to
  hear it, then report it with the call id.
- **Too short to judge**: the call ended before the flow could be checked (usually the line dropped).
- **Did not connect**: the phone line did not connect after three tries. Nothing was checked. One of
  these is telephony; the same bot not connecting every day is worth raising with Raya.
- **Front desk sent the caller to the right bot**: fails when a job seeker reaches the employer bot or
  the other way round, or when the front desk never hands the caller on.

## Running it yourself

You need: a GitHub account, a copy of the Prompt Tuner repository, and access to two Raya accounts.

1. **Get the repository.** Ask Parth for access, or make your own copy (fork) of it on GitHub.
2. **Collect three keys.** Never paste them into a file, a chat or an email; they go only into
   GitHub's secret settings in step 3.
   - `RM_RAYA_API_TOKEN`: an API key for the Rojgar Mitra Raya account. Create one in the Raya console
     (console.getraya.app) while signed in to that account, or ask Raya support to issue one.
   - `RAYA_API_TOKEN` and `RAYA_BASE_URL`: the key and API address of the Raya account that holds the
     **test caller** agent. Today that is the Blue Dots account; Parth can share access, or you can
     create your own test caller agent (see "Your own test caller" below).
3. **Add them as GitHub secrets.** In the repository on GitHub: Settings, then Secrets and variables,
   then Actions, then New repository secret. Add `RM_RAYA_API_TOKEN`, `RAYA_API_TOKEN` and
   `RAYA_BASE_URL`.
4. **Set up the email.** The report is sent through Gmail. Run once on a computer, with the
   repository checked out:
   `python3 raya/regression/setup_gmail_oauth.py <path to your Google OAuth client file>`
   The steps to get that file are in `raya/regression/README.md` ("LIVE: Gmail via Google Cloud
   Console"). The script stores the three `GMAIL_OAUTH_*` secrets in GitHub for you.
5. **Choose who gets the email.** Add a secret `GMAIL_TO_UP` with the addresses, separated by commas
   (for example `you@org.in,colleague@org.in`). Change it any time; the next run uses the new list.
6. **Run it once by hand to check.** On GitHub: Actions, then "Prompt Tuner Regression", then
   "Run workflow", choose mode `up`, and press Run. A short test: set "Stop after this many calls" to 1.
   The email arrives when the run finishes (about 10 minutes per call).

After that it runs by itself every morning.

## Your own test caller (optional)

The test caller is one Raya agent with its own phone number that plays a written persona. To use
your own instead of the Blue Dots one: create an agent on your Raya account, give it an inbound
number, copy its id into `TESTER_UUID` in `raya/overnight/overnight_sweep.py`, and use that
account's key as `RAYA_API_TOKEN`. The personas it plays are in `raya/personas/rojgar-mitra/`.

## Changing what is tested

- **Add or change a test call:** edit `raya/regression/up-fleet.json`. Each entry names a persona file,
  the bot the caller should reach (`KKB` = job seeker bot, `DKB` = employer bot), and one line saying
  what it tests. A persona is a plain-language description of the caller in
  `raya/personas/rojgar-mitra/`; copy an existing one and change the details.
- **If the front desk or employer bot is replaced on Raya:** put the new agent ids in
  `up-fleet.json`. The helpline number is read from the front desk itself, so it never needs updating.

## Files

| File | What it is |
|---|---|
| `raya/regression/up-fleet.json` | The UP bots and the test calls |
| `raya/regression/up_nightly.py` | Places the calls, checks the routing, removes test job posts |
| `raya/regression/live_results.py`, `grade_call.py` | Check each call |
| `raya/regression/build_digest.py` | Builds the email (`DIGEST_SCOPE=up`) |
| `.github/workflows/regression.yml` | The schedule (job `up`) |
