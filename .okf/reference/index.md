# Reference

* [2e Dark Sun rules](2e-dark-sun/index.md) - Tables from the 2e books (thieving skills, races and level limits, gladiator and psionicist rules) with page citations, checked against DSUN.EXE.
* [AD&D 2e Dark Sun books](tabletop-books.md) - The 25 tabletop PDFs as a rules source: per-page text and a keyword index from tools/pdf_index.py, and how to query them.
* [Dark Sun data formats](dark-sun-data-formats.md) - Working notes on the DS1/DS2 GFF container, chunk types, images, SCMD sprites and GPL, verified with tools/gff.py.
* [DS2 script object-field map](ds2-field-map.md) - DS2's GPL field numbers (OBJEX FNFO 1-3), their DS1 equivalents, and which the translator maps (core.fpath).
* [DS2 sub-maps](ds2-sub-maps.md) - Each DS2 region's sub-maps (REQUEST 33 border, REQUEST 34 picture, entry cells), computed borders resolved, overlap checks; from tools/translate/submaps.py.
* [DS2 REQUEST codes](ds2-request-codes.md) - What each DS2 GPL REQUEST code does (DSUN.EXE overlay 35), which DS1 codes keep their meaning, and what the translator maps.
* [Free 3D art assets](free-art-assets.md) - Free meshes, rigs, animations, creatures, gear and materials for the rendered sprites, each licence as read on its page and what it lets us ship.
* [GemRB reference](gemrb-reference.md) - Doc/source/IESDP links and the GemRB 0.9.5 engine facts the darksun GameType depends on.
* [GemRB upstream PR checklist](gemrb-upstream-checklist.md) - The musts for every upstream PR task in about 40 lines; READ FIRST for every `upstream` task.
* [GemRB upstream MR conventions](gemrb-upstream-mrs.md) - Distilled standards for submitting upstream PRs to github.com/gemrb/gemrb, from CONTRIBUTING.md, CI configs, and all 648 PRs.
* [Building GemRB from source](gemrb-source-build.md) - tools/gemrb_build.py: RelWithDebInfo builds with .pdb files into gemrb-build\<name>-install, running the suite on them, reading crash dumps with cdb.
* [Profiling with Tracy](tracy-profiling.md) - Building GemRB with Tracy, profiling a harness scenario, and the first area-load profile (byte-wise BCS parsing dominates).
* [Classic IE area backgrounds](ie-area-art.md) - The exported BG1/BG2/PST/IWD/IWD2 area backgrounds (extract/ie, reference only) and the curated areas the area3d renders aim for.
* [Reference games](reference-games.md) - Install locations of the original Dark Sun games and of the IE games used as compatibility and design references.
* [Repository layout and commands](repository-layout.md) - Where everything lives in dsport/ and the commands to extract, build, play and test.
* [DS1 screen captures](ds1-captures.md) - The user's DOSBox captures of the original DS1 (party, spells, UI, region 07, sell screen) and how to take more.
* [DS2 screen captures](ds2-captures.md) - The user's DOSBox captures of the original DS2: default party values, inventory, USE, stores, dialog, and the paper (notes) and bone (loot) window frames to reuse.
