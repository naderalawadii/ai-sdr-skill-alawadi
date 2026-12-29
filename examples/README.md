# Try the scripts without any tools connected

These records use made-up companies on the reserved `.test` domain. They show
three outcomes of the scoring: Hot, Warm and dropped.

```bash
python skills/ai-sdr/scripts/sdr.py init -w ./sdr-workspace
# In sdr-workspace/config.json: set "_template": false and add one rep under "team"
python skills/ai-sdr/scripts/sdr.py pipeline -w ./sdr-workspace \
    --in examples/sample-candidates.json --date 2026-03-10 --ignore-quota
```

Expected:

| Record | Outcome | Why |
|---|---|---|
| Example Last Mile Co | Hot | Full fit, a sourced expansion signal one week old, verified email for the economic buyer |
| Example Cold Chain LLC | Warm | Good fit, but the only signal is evergreen and the email is catch-all |
| Example Ride Hailing | Dropped | Matches an Anti-ICP rule and fails the industry must-have |
| Example FMCG Distribution | Warm | The funding signal has no source link, so it earns no points and cannot make the lead Hot |
