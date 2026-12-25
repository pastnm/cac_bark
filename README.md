# cac

Don't ask me, I don't know what I'm doing
[.](https://invalidunit.github.io/cac_bark/)

## Running the monitor

Settings remain in `Library/Preferences`. The workflow reads the existing
`_KEY` Actions secret only in the monitor step. The implementation uses Python 3
and curl on Ubuntu. Run `python3 -m unittest -v` for offline tests. Select
**preview** under Run workflow to check live data without saving or notifying.
Local previews use `DRY_RUN=1 python3 monitor.py`.

Individual source errors appear as warnings. No usable results, a failed
notification or a failed cache commit fails the run. The separate daily
cleanup targets completed main.yml runs older than seven days. Manually
running cleanup only lists the count.

CAC staggers dispatch checks by one minute and backs off on throttling.
A missing app with a previous cache requires ten 404 observations before
the removal notification. Invalid responses do not count.
