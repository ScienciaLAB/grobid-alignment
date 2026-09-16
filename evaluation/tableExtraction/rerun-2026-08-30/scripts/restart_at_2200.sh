#!/bin/bash
# Watchdog: at 22:00, restart the PubTables stage if it is not complete and not running.
set -u
RERUN=/Volumes/ExtremePro/sciencialab/grobid-alignment-project/grobid-alignment/evaluation/tableExtraction/rerun-2026-08-30
LOG=$RERUN/scripts/pubtables_stage.log
WLOG=$RERUN/scripts/watchdog.log

now=$(date +%s)
target=$(date -j -f "%Y-%m-%d %H:%M:%S" "$(date +%Y-%m-%d) 22:00:00" +%s)
if [ "$now" -lt "$target" ]; then
  sleep $((target - now))
fi

echo "[$(date '+%F %T')] watchdog fired" >> $WLOG

if grep -q "ALL REMAINING STAGES COMPLETE" $LOG; then
  echo "[$(date '+%F %T')] stage already complete, nothing to do" >> $WLOG
  exit 0
fi
if pgrep -f "pubtables_stage.sh" >/dev/null; then
  echo "[$(date '+%F %T')] stage still running, nothing to do" >> $WLOG
  exit 0
fi

# start grobid server if down
if ! curl -s -m 3 http://localhost:8070/api/isalive | grep -q true; then
  echo "[$(date '+%F %T')] starting grobid server" >> $WLOG
  cd ~/development/projects/grobid
  export JAVA_HOME=$(/usr/libexec/java_home -v 21.0.2)
  export PYTHONHOME=/Users/lfoppiano/.local/share/uv/python/cpython-3.11.13-macos-aarch64-none
  VENV=/Users/lfoppiano/development/projects/delft/.venv
  LIBPATH="$PWD/grobid-home/lib/mac_arm-64:$VENV/lib:$VENV/lib/python3.11/site-packages/jep:$PYTHONHOME/lib"
  nohup $JAVA_HOME/bin/java -Djava.library.path="$LIBPATH" \
    -jar grobid-service/build/libs/grobid-service-0.9.2-SNAPSHOT-onejar.jar \
    server grobid-home/config/grobid.yaml >> $RERUN/scripts/grobid-server-watchdog.log 2>&1 &
  for i in $(seq 1 120); do
    curl -s -m 3 http://localhost:8070/api/isalive 2>/dev/null | grep -q true && break
    sleep 3
  done
fi

if curl -s -m 3 http://localhost:8070/api/isalive | grep -q true; then
  echo "[$(date '+%F %T')] relaunching pubtables stage" >> $WLOG
  cd $RERUN/scripts
  nohup bash $RERUN/scripts/pubtables_stage.sh >> $LOG 2>&1 &
else
  echo "[$(date '+%F %T')] ERROR: grobid server did not come up; stage not relaunched" >> $WLOG
fi
