# Stream consumer-group dead-letter (XDLQ) coverage.
#
# COMMIT_MESSAGE (phase 4): "tests: stream XDLQ MOVE/LIST/INFO/REPLAY/PURGE, RDB, AOF, XINFO FULL"
#
# Tests must be self-contained: the suite runs cases in parallel against one server.

start_server {
    tags {"stream"}
} {
    test {XDLQ HELP returns text} {
        set h [r XDLQ HELP]
        assert {[llength $h] > 3}
        assert {[string match *MOVE* [lindex $h 1]]}
    }

    test {XDLQ MOVE removes PEL entry and LIST shows metadata} {
        r DEL dlqt-move
        r XADD dlqt-move 1-0 k v
        r XGROUP CREATE dlqt-move dlqg 0
        r XREADGROUP GROUP dlqg cons1 STREAMS dlqt-move >
        assert_equal 1 [llength [r XPENDING dlqt-move dlqg - + 10]]

        set mv [r XDLQ MOVE dlqt-move dlqg IDS 1 1-0 REASON poison]
        assert_equal $mv {moved}

        assert_equal 0 [llength [r XPENDING dlqt-move dlqg - + 10]]

        set rows [r XDLQ LIST dlqt-move dlqg]
        assert_equal 1 [llength $rows]
        set row [lindex $rows 0]
        assert_equal 1-0 [lindex $row 0]
        assert_equal poison [lindex $row 1]
        assert_equal cons1 [lindex $row 2]
    }

    test {XDLQ INFO summary} {
        r DEL dlqt-info
        r XADD dlqt-info 1-0 k v
        r XGROUP CREATE dlqt-info dlqg 0
        r XREADGROUP GROUP dlqg c0 STREAMS dlqt-info >
        r XDLQ MOVE dlqt-info dlqg IDS 1 1-0 REASON r1
        set info [r XDLQ INFO dlqt-info dlqg]
        assert_equal 1 [dict get $info dlq-count]
        assert_equal 1-0 [dict get $info first-dlq-id]
        assert_equal 1-0 [dict get $info last-dlq-id]
    }

    test {XDLQ REPLAY reattaches to consumer PEL} {
        r DEL dlqt-replay
        r XADD dlqt-replay 1-0 k v
        r XGROUP CREATE dlqt-replay dlqg 0
        r XREADGROUP GROUP dlqg c1 STREAMS dlqt-replay >
        r XDLQ MOVE dlqt-replay dlqg IDS 1 1-0 REASON z
        set rp [r XDLQ REPLAY dlqt-replay dlqg cons2 IDS 1 1-0]
        assert_equal $rp {replayed}
        assert_equal 0 [dict get [r XDLQ INFO dlqt-replay dlqg] dlq-count]
        assert_equal 1 [llength [r XPENDING dlqt-replay dlqg - + 10]]
        set pe [lindex [r XPENDING dlqt-replay dlqg - + 10] 0]
        assert_equal 1-0 [lindex $pe 0]
        assert_equal cons2 [lindex $pe 1]
    }

    test {XDLQ PURGE drops metadata only} {
        r DEL dlqt-purge
        r XADD dlqt-purge 2-0 k v
        r XGROUP CREATE dlqt-purge dlqg 0
        r XREADGROUP GROUP dlqg c1 STREAMS dlqt-purge >
        r XDLQ MOVE dlqt-purge dlqg IDS 1 2-0 REASON x
        set pg [r XDLQ PURGE dlqt-purge dlqg IDS 1 2-0]
        assert_equal $pg {purged}
        assert_equal 0 [dict get [r XDLQ INFO dlqt-purge dlqg] dlq-count]
        assert_equal 0 [llength [r XPENDING dlqt-purge dlqg - + 10]]
        assert_equal 1 [r XLEN dlqt-purge]
    }

    test {XCLAIM skips dead-lettered IDs} {
        r DEL dlqt-claim
        r XADD dlqt-claim 3-0 k v
        r XGROUP CREATE dlqt-claim dlqg 0
        r XREADGROUP GROUP dlqg c1 STREAMS dlqt-claim >
        r XDLQ MOVE dlqt-claim dlqg IDS 1 3-0 REASON noclaim
        set cl [r XCLAIM dlqt-claim dlqg c2 0 3-0]
        assert_equal 0 [llength $cl]
    }

    test {XINFO STREAM FULL reports dlq fields} {
        r DEL dlqt-xinfo
        r XADD dlqt-xinfo 4-0 k v
        r XGROUP CREATE dlqt-xinfo dlqg 0
        r XREADGROUP GROUP dlqg c1 STREAMS dlqt-xinfo >
        r XDLQ MOVE dlqt-xinfo dlqg IDS 1 4-0 REASON meta
        set reply [r XINFO STREAM dlqt-xinfo FULL]
        set group [lindex [dict get $reply groups] 0]
        assert_equal 1 [dict get $group dlq-count]
        assert_equal 4-0 [dict get $group first-dlq-id]
        assert_equal 4-0 [dict get $group last-dlq-id]
    }
}

start_server {tags {"stream needs:debug"} overrides {appendonly yes aof-use-rdb-preamble no}} {
    test {XDLQ state survives DEBUG RELOAD (RDB)} {
        r DEL dlqt-rdb
        r XADD dlqt-rdb 1-0 k v
        r XGROUP CREATE dlqt-rdb dlqg 0
        r XREADGROUP GROUP dlqg c1 STREAMS dlqt-rdb >
        r XDLQ MOVE dlqt-rdb dlqg IDS 1 1-0 REASON rdbok
        assert_equal 1 [dict get [r XDLQ INFO dlqt-rdb dlqg] dlq-count]

        r DEBUG RELOAD

        assert_equal 1 [dict get [r XDLQ INFO dlqt-rdb dlqg] dlq-count]
        set rows [r XDLQ LIST dlqt-rdb dlqg]
        assert_equal rdbok [lindex [lindex $rows 0] 1]
    }

    test {XDLQ state survives AOF rewrite} {
        waitForBgrewriteaof r
        r DEL dlqt-aof
        r XADD dlqt-aof 1-0 k v
        r XGROUP CREATE dlqt-aof dlqg 0
        r XREADGROUP GROUP dlqg c1 STREAMS dlqt-aof >
        r XDLQ MOVE dlqt-aof dlqg IDS 1 1-0 REASON aofok LASTCONSUMER c1 MOVEDAT 42 LASTDELIVERY 40 ATMOVEDELIVERYCOUNT 3 DLQREPLAYS 0 LASTREPLAYEDAT 0 LASTREPLAYCONSUMER ""

        r bgrewriteaof
        wait_for_condition 1000 10 {
            [s aof_rewrite_in_progress] eq 0
        } else {
            fail "AOF rewrite did not finish"
        }

        r debug loadaof

        assert_equal 1 [dict get [r XDLQ INFO dlqt-aof dlqg] dlq-count]
        set rows [r XDLQ LIST dlqt-aof dlqg]
        assert_equal aofok [lindex [lindex $rows 0] 1]
        assert_equal 42 [lindex [lindex $rows 0] 3]
        assert_equal 40 [lindex [lindex $rows 0] 4]
        assert_equal 3 [lindex [lindex $rows 0] 5]
    }
}
