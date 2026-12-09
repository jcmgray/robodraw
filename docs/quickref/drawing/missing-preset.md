# Drawing has no preset 'foo' yet

`Drawing has no preset 'foo' yet.` means a preset name is missing from
[`d.presets`](#Drawing.presets). Check the spelling, or define a new preset after creating the
drawing with `d.presets["foo"] = {"color": "orange"}` before using
`preset="foo"`. An unknown preset is skipped.

See [Combine style presets](combine-presets.md) for an example.
