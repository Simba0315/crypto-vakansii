#!/bin/bash
# capped.sh <command ...>: runs a program under a memory limit of its own (a cgroup), so that it can never take the memory of the program
# that keeps GitHub's machine in touch with GitHub. Past the limit the program goes on in swap, slower; nothing else is pushed out.
# Why (24 Dec 2026): two runs in a row (51402109869, 51415184238) ended two hours into "Build site" with "The hosted runner lost
# communication with the server ... starves it for CPU/Memory", nothing was uploaded and no log was left. Tried on a machine of the same
# kind first: a program of 20 GB finished in 2 minutes on 16 GB, with 3 GB always free for the rest.
G=/sys/fs/cgroup/hrn$$          # one group a call, so that the peak printed below is this program's own
if [ "$(stat -fc %T /sys/fs/cgroup 2>/dev/null)" = cgroup2fs ] && sudo -n true 2>/dev/null; then
  echo "+memory +cpu" | sudo tee /sys/fs/cgroup/cgroup.subtree_control > /dev/null
  sudo mkdir -p $G && echo "${HRN_MEM_MAX:-12800M}" | sudo tee $G/memory.max > /dev/null && echo 50 | sudo tee $G/cpu.weight > /dev/null \
    && echo $$ | sudo tee $G/cgroup.procs > /dev/null
fi
echo "memory limit: $(cat $G/memory.max 2>/dev/null || echo none), in the group: $(cat /proc/self/cgroup 2>/dev/null)"
nice -n 5 "$@"
R=$?
echo "memory: most $(( $(cat $G/memory.peak 2>/dev/null || echo 0) / 1048576 )) MB, now in swap $(( $(cat $G/memory.swap.current 2>/dev/null || echo 0) / 1048576 )) MB, most in swap $(( $(cat $G/memory.swap.peak 2>/dev/null || echo 0) / 1048576 )) MB; $(grep -h oom_kill $G/memory.events 2>/dev/null | tr '\n' ' ')"
free -m | sed -n 2,3p
exit $R
