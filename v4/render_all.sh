#!/bin/bash
cd "$(dirname "$0")"
B=../blender/tools/blender.sh
$B nn_test.blend -o //render/f_#### -s 1260 -e 1436 -a > /tmp/v4_r0.log 2>&1 &
$B nn_test.blend -o //render/f_#### -s 1437 -e 1613 -a > /tmp/v4_r1.log 2>&1 &
$B nn_test.blend -o //render/f_#### -s 1614 -e 1789 -a > /tmp/v4_r2.log 2>&1 &
wait
echo RENDER_DONE
