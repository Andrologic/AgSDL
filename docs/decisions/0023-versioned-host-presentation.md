# 0023. Versioned host presentation files

An author can share the launch hint that belongs to a version. The
[project manifest](../../spec/project.md#host-presentation-files) selects
each host's file. The [archive](../../spec/archive.md) puts those bytes in
the snapshot and in the Git tree for each revision. An archive-only
directory would need its own way to associate earlier hints with Git
commits and to carry the files through unpacking and re-export.

The prototype round trip through Macro, Argentic and the reference tool
confirmed that a host can reuse the hint and other readers can preserve it
without decoding it. Presentation never enters the assembled document, so
the language contract remains AgSDL 0.4.0.

The project and archive formats advance independently of the language.
The original formats remain readable. Experimental markers remain readable
because changing an old manifest would also change its Git commit ID.

[Issue #32](https://github.com/Andrologic/AgSDL/issues/32) records the
original choice of layouts.
