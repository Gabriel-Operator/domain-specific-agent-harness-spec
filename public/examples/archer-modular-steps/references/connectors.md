# Connections

This playbook needs **no account or connector**. It reads one public website and writes files.

| What | Needed for | Without it |
| --- | --- | --- |
| Network access to the brand's website | `agent/read/processing/scripts/read_site.py --url` | Read the page with your own web or browser tool, save its HTML, and run `read_site.py --url <url> --html <file>`. Photos are then recorded by address only, so mark colors you could not see as `inferred`. |
| Python 3.8 or newer | All scripts | Nothing to install: the scripts use the standard library only. |

## Running it in Gabriel instead

The same playbook runs as **Brand identity** in Archer's Playbook Studio, where Gabriel runs this folder’s scripts on the persona’s Studio computer, records approvals and runs the judge after each step. To run it there from Claude or another client, connect Archer's persona MCP server and start the playbook from its tools. The skill alone never grants access to Gabriel, a provider account or publishing.
