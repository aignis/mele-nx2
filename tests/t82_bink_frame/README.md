# T82: identify Bink file and frame of original capture 001

IDENTIFIED: GLO_Relay_LOAD.bik, Bink frame 2 (one-based), index1 (zero-based).
Presentation timestamp relative to movie start: 333333/10000000 seconds,
approximately0.0333333s. This is the frame supplying the captured final draw's
Y0x59906000 / UV0x59d81800. Capture/flip serial1 is NOT Bink frame1.

## Evidence recovered from original snapshots

No new QEMU run or rewritten capture was used. The original 001 contains all
the required links. The script also checks original002?004 as continuity controls.
Every ext4 capture is hashed against its original run-20261122-movie file.
001 SHA-256 is72ae200eeb4966901f6dba6cc060b5ab3a58713150ba1918e644bbad0d041e90.

1. The original log records selection, open and complete read of
   /app0/BioGame/Movies/GLO_Relay_LOAD.bik before JOBDUMP flip1.
   Asset SHA-256 is
   a7e926d4a61f9be603ae325fd5dc565c8ff0bc229f2c3cf78bc81e54c7e3821b.
   It is KB2j,2880?1620,399 frames. At guest0x12b109f0 the capture contains
   all15964204 bytes, exactly equal to that asset, not just a matching header.

2. The captured owner at0x129e7e00 has the file pointer at+0x20 and the
   Bink instance pointer0x12b00a00 at+0x70.
   The instance prefix is Width2880,Height1620,Frames399,
   FrameNum3,LastFrameNum2,FrameRate10000000,FrameRateDiv333333.
   Those public-prefix names are consistent with the independent
   [Bink ABI stub](https://github.com/TheSuperHackers/bink-sdk-stub/blob/master/bink.h).
   That older stub is context, not assumed authoritative for private PS4 fields.
   The interpretation is cross-checked against actual file pointers and the
   subsequent original snapshots.

3. Instance+0x1c0 points to GPU context0x12a73018.
   Context+0xf0 points back to the same instance.
   Context+(0x300,0x310), +(0x340,0x350), +(0x380,0x390) point to the
   three Y/UV texture-object pairs. Each texture object's+0x18 holds the
   corresponding guest plane address.
   Ring pairs are:
   slot0=0x56e3ae00/0x572b6600,
   slot1=0x583a0700/0x5881bf00,
   slot2=0x59906000/0x59d81800.
   These private offsets are observed for this game's captured object layout;
   they are not introduced as a universal Bink ABI.

4. The actual captured draw uses slot2. The script decodes its original
   SET_SH_REG packets: Y is the inline pixel descriptor; UV is loaded through
   pixel SRT0x4b900540. Thus both surfaces are linked to this instance, not
   merely inferred from equal dimensions or a nearby file-open event.

5. The original frame-index table starts at file offset0x3c.
   Frame1 starts0x67c, frame2 starts0x2ade8, frame3 starts0x32c44
   (the keyframe bit is removed from table entries).
   Instance pointer at+0xc0 is0x12b43634, exactly file_base+0x32c44:
   the next frame3 position. This independently co-validates FrameNum3.
   We label this as an observed pointer relation; its private field's API name
   is not assumed.

6. In original captures001/002/003/004, public counters are respectively
   FrameNum3/4/5/6 and LastFrameNum2/3/4/5. The captured draws use
   rings2/0/1/2. Every one matches LastFrameNum modulo3.
   Every instance pointer at+0xc0 matches the appropriate next-frame table
   offset, and the complete file, owner and bidirectional GPU links persist.
   This distinguishes the decoded/presented surface's last frame from the
   already advanced next-frame counter. The source of001's final planes is2.

## Boundaries

This identifies the frame feeding the planes in replay001. It does not identify
the real camera photo's frame, validate an independent decoder, or explain the
initial zero coefficient masks. The GPU context's private names are inferred
only where noted; all pointer values are observed in the original capture.

The original VideoOut log requests flip1 at0x56420000, while the captured draw
renders the replay target0x55c20000. We retain that distinction: this task
identifies the draw's movie planes, not a claim about what the original
VideoOut flip or console photo actually displayed.

The original log/capture are from the archived20261122 run, not a newly booted
09 guest. They are the inputs used by the 09 video_core replay. No new game
execution, runtime patch, graphics fix or NRO is delivered.

## Reproduce and publication scope

Run identify.py with an external result directory under/home/icasula.
It streams the four existing captures and original counterparts, validates
full asset equality, pointer chains, frame-table relations and actual PM4 draw
descriptors, and writes only selected metadata and relevant original log lines.
It asserts all required relations before reporting IDENTIFIED.
Dependencies and absolute paths are explicit in the script and results.

The first discovery scan found two dimension-prefix candidates: a zero-counter
copy at0x6fff400 and the live linked instance at0x12b00a00. The conclusion uses
the complete file/owner/GPU/draw/continuity chain, not that heuristic alone.
No video, JPEG, memory dump, coefficient payload or capture file is committed.
