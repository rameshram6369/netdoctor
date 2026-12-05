# Walkthrough: how netdoctor works

Read `netdoctor.py` from top to bottom with this page open. It is one file.

## 1. The five layers (`LAYERS`, `ADVICE`)
Two simple lists at the top. `LAYERS` has the order of the checks. `ADVICE` has the text to show when that check fails first.

## 2. `local_ip()`
Opens a UDP socket towards 8.8.8.8 but sends nothing. The OS picks the network card it would use, and we read our own IP from it. An address starting with `169.254` means DHCP failed, so we treat it as "no IP".

## 3. `default_gateway()`
Finds the router address. On Linux it reads `/proc/net/route` (the row with destination `00000000`, the address is stored in reverse hex). On Windows it reads the output of `route print`.

## 4. `ping()` and `tcp_open()`
`ping()` runs the normal ping command (`-n` on Windows, `-c` on Linux). `tcp_open()` tries to connect to a port. A connect that works means the path is open.

## 5. `run_checks()`
Runs the five checks in order and returns a list of (step, passed, detail). Two small details:
- Step 3 uses `8.8.8.8` on port 53, so DNS is not involved. That is how we separate "no internet" from "DNS broken".
- If the router does not answer ping but step 3 works, the router is passing traffic, so step 2 passes with a note.
- `--simulate` forces failures from a chosen step onward. It is for practice.

## 6. `first_failure()`
Returns the first step that failed. This is the key idea of the project.

## 7. `print_report()` and `ticket_note()`
Print the result for the engineer, and a plain note for the ticket.

## Interview questions you can answer after reading this
1. **Why check in this order?** Each step depends on the one before. If the IP is missing, nothing after it can work.
2. **Why test 8.8.8.8 without DNS?** To tell "no internet" apart from "DNS is broken".
3. **Router blocks ping but internet works. What do you do?** Mark the router as fine, because traffic passes through it.
4. **What does a 169.254.x.x address mean?** The PC did not get an address from DHCP.
5. **What would you add next?** A check for a proxy, and a check of the system clock for HTTPS errors.
6. **What is not finished?** I have not run the Windows path on a real Windows PC.
