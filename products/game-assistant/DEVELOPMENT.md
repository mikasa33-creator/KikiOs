# Game Assistant Development Notes

## License boundary

Before implementing integrations, read:

- [Third-party software audit](THIRD-PARTY-LICENSES.md)
- [Lutris integration contract](LUTRIS-INTEGRATION.md)
- [Component evaluation license](LICENSE)

Game Assistant is a separately licensed prototype. The KikiOS Core and third-party components retain their own licenses.

## Run the current MVP

From this directory on Debian 13:

```bash
PYTHONPATH=src python3 -m kiki_game_assistant
```

Install the system packages documented in [README.md](README.md). The current MVP is intended to scan locally selected paths and report installed gaming tools; it does not install packages or change Lutris/Wine settings.

## Run boundary tests

```bash
python3 -m unittest discover -s tests -v
```

The tests reject imports from Lutris implementation modules and a vendored Lutris Python package. They do not prove legal compliance or inspect binary dependencies in a release image.

## Future Lutris backend

All new Lutris operations must be centralized in `src/kiki_game_assistant/backends/lutris_cli.py` and follow [LUTRIS-INTEGRATION.md](LUTRIS-INTEGRATION.md). Do not add Lutris imports to the GUI, scanner, hardware checks, or other application modules.

Keep operations read-only until the UI has explicit confirmation, backup, and recovery behavior for a specific documented operation.
