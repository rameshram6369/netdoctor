# netdoctor

A small Python tool that answers one question: **"My internet is not working. Why?"**

> **Learning project.** I built this to practise IT support troubleshooting. It is small on purpose, so I can explain every line. It is not a production monitoring tool.

## Demo video

https://github.com/user-attachments/assets/b7b5911d-56f1-4eaa-975f-b9e75060ce27

*83-second demo with voiceover. The simulated fault run is labelled SIMULATED on screen.*

## The idea

When a user says "no internet", a support engineer checks things in a fixed order. The first check that fails shows where the problem is. `netdoctor` runs the same 5 checks:

| Step | Check | If it fails first, the likely cause is |
|---|---|---|
| 1 | Does the PC have an IP address? | Cable / Wi-Fi / DHCP |
| 2 | Does the router (default gateway) answer? | Local network or router |
| 3 | Can it reach the internet by IP (8.8.8.8)? | ISP or router WAN |
| 4 | Can it look up a name (example.com)? | DNS |
| 5 | Can it open a website over HTTPS? | Proxy, firewall, or wrong date/time |

It then prints the likely cause, a next step to try, and (with `--ticket`) a short note you can paste into a helpdesk ticket.

## How to run

You need Python 3.8 or newer. No packages to install. Works on Windows and Linux.

```
python netdoctor.py                 # run the 5 checks on this PC
python netdoctor.py --ticket        # also print a ticket note
python netdoctor.py --simulate dns  # pretend DNS is broken (for practice and demos)
```

`--simulate` takes `ip`, `gateway`, `internet`, `dns` or `https`. It fakes a failure at that step and every step after it, the way a real fault would behave. Output marked `SIMULATED` is not a real network problem.

Real output is saved in the [`sample/`](sample) folder.

## Example (simulated DNS fault)

```
[PASS] 1. Local IP address          172.20.154.62
[PASS] 2. Default gateway           172.20.0.1 (no ping reply, router blocks ping, but traffic passes)
[PASS] 3. Internet by IP (no DNS)   8.8.8.8
[FAIL] 4. DNS name lookup           example.com did not resolve
[FAIL] 5. HTTPS website             https://example.com failed
RESULT: first failing layer = 4. DNS name lookup
```

Steps 1 to 3 pass and step 4 fails, so the internet works but names do not resolve. That points to DNS.

## Tests

```
python -m unittest -v
```

5 small tests check the decision logic (which step is "first to fail" and that every step has advice).

## Files

- `netdoctor.py` - the whole tool (one file)
- `test_netdoctor.py` - tests
- `WALKTHROUGH.md` - plain explanation of each part, with interview questions
- `sample/` - real saved outputs
- `demo/` - demo video with voiceover (`netdoctor-demo.mp4`) and its narration script (`narration.txt`)

## Limits (honest notes)

- Some routers block ping. If the internet works, netdoctor still passes step 2 and says so.
- It checks one test server and one test website, so it can only point to a likely cause.
- Tested on Linux. The Windows code path (`route print`, `ping -n`) is written but I have not run it on a Windows PC yet.
