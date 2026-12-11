# Business Days – holiday data

Holiday calendars used by the **Business Days** Mac app: Hong Kong, New York (Fed and NYSE), United Kingdom (London), China (banks/interbank and SSE/SZSE, with make-up working days), Singapore, Philippines, Indonesia (incl. cuti bersama), Vietnam, Malaysia (Kuala Lumpur), Thailand (Bank of Thailand) and Australia (Sydney/NSW).

- **How the list is updated:** `holidays.json` is rebuilt automatically on 30 November and on the 1st of every month (see `.github/workflows/update.yml`). The rebuild uses the newest release of [python-holidays](https://github.com/vacanza/holidays), plus the corrections listed in `make_data.py`.
- **When it is saved:** a new version is saved only if it passes the checks in `validate()` and something actually changed.
- **How the app uses it:** the app downloads `holidays.json` when it starts and once a day after that. It runs its own checks and keeps its current list if anything looks wrong.
- **Refresh by hand:** open the **Actions** tab, choose **Update holidays**, then click **Run workflow**.

Holiday dates come from government announcements. Always confirm critical dates with the official source.
