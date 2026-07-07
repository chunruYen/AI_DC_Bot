#!/bin/bash
# sleepwatcher.sh — 由 sleepwatcher daemon 呼叫
# 呼叫方式：sleepwatcher.sh sleep | sleepwatcher.sh wake

case "$1" in

sleep)
    launchctl stop com.dcbot.bot
    ;;

wake)
    launchctl start com.dcbot.bot
    ;;

*)
    echo "用法: $0 [sleep|wake]" >&2
    exit 1
    ;;
esac
