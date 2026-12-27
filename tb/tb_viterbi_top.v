module tb_viterbi_top;

    reg         clk;
    reg         rstn;
    reg         viterbi_enable;
    reg  [15:0] input_data;
    wire [7:0]  output_data;
    wire        output_done;

    viterbi_top dut (
        .clk            (clk),
        .rstn           (rstn),
        .viterbi_enable (viterbi_enable),
        .input_data     (input_data),
        .output_data    (output_data),
        .output_done    (output_done)
    );

    // Clock generation: 10 ns period (100 MHz sim clock)
    initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
    end

    // Global watchdog timeout
    integer sim_cycles;
    initial begin
        sim_cycles = 0;
        forever begin
            @(posedge clk);
            sim_cycles = sim_cycles + 1;
            if (sim_cycles >= 600000) begin
                $display("FAIL: GLOBAL WATCHDOG TIMEOUT at cycle %0d", sim_cycles);
                $finish;
            end
        end
    end

    // Counters and vector storage
    reg [15:0] clean_cw_mem [0:255];
    reg [7:0]  clean_exp_mem [0:255];

    integer total_fail;
    localparam INSTRUCTOR_COUNT = 1025;
    integer instructor_pass;
    integer instructor_fail;

    integer ef52_pass;
    integer ef52_fail;

    integer clean_pass;
    integer clean_fail;

    integer err_pass;
    integer err_fail;
    integer err1_total;
    integer err1_pass;
    integer err1_recov;
    integer err2_total;
    integer err2_pass;
    integer err2_recov;

    integer tie_any_total;
    integer tie_any_recov;
    integer tie_any_1bit_total;
    integer tie_any_1bit_recov;
    integer tie_any_2bit_total;
    integer tie_any_2bit_recov;

    integer tie_min_total;
    integer tie_min_recov;
    integer tie_min_1bit_total;
    integer tie_min_1bit_recov;
    integer tie_min_2bit_total;
    integer tie_min_2bit_recov;

    integer corner_pass;
    integer corner_fail;

    function [4:0] popcount16;
        input [15:0] val;
        integer idx;
        begin
            popcount16 = 5'd0;
            for (idx = 0; idx < 16; idx = idx + 1) begin
                popcount16 = popcount16 + {4'b0000, val[idx]};
            end
        end
    endfunction

    function [8*9-1:0] state_to_str;
        input [1:0] st;
        begin
            case (st)
                2'b00: state_to_str = "ST_IDLE  ";
                2'b01: state_to_str = "ST_LOAD  ";
                2'b10: state_to_str = "ST_DECODE";
                2'b11: state_to_str = "ST_DONE  ";
            endcase
        end
    endfunction

    task log_ef52_cycle;
        input integer cyc;
        begin
            $display(
                "TRACE C%0d state=%0s step_cnt=%0d init=%0b en=%0b done=%0b rx_pair=%02b surv_dec=%04b pm=[%0d,%0d,%0d,%0d] hist=[%08b,%08b,%08b,%08b] out=%08b(0x%02X)",
                cyc,
                state_to_str(dut.u_fsm.state),
                dut.u_fsm.step_cnt,
                dut.u_fsm.init,
                dut.u_fsm.en,
                output_done,
                dut.u_fsm.rx_pair,
                dut.u_acsu.surv_dec,
                dut.u_acsu.pm_s00,
                dut.u_acsu.pm_s01,
                dut.u_acsu.pm_s10,
                dut.u_acsu.pm_s11,
                dut.u_smu.hist_s00,
                dut.u_smu.hist_s01,
                dut.u_smu.hist_s10,
                dut.u_smu.hist_s11,
                output_data,
                output_data
            );
        end
    endtask

    // Run one normal frame starting from ST_IDLE and returning to ST_IDLE after ST_DONE
    task run_single_frame;
        input  [15:0] cw;
        input  [7:0]  exp_out;
        output        pass_flag;
        output        acsu_tie_flag;
        output        min_tie_flag;
        integer       k;
        reg           done_seen;
        reg     [2:0] min_pm;
        integer       min_cnt;
        begin
            pass_flag     = 1'b1;
            acsu_tie_flag = 1'b0;
            min_tie_flag  = 1'b0;
            done_seen     = 1'b0;

            // C1: assert viterbi_enable=1 in ST_IDLE
            @(negedge clk);
            rstn           = 1'b1;
            viterbi_enable = 1'b1;
            input_data     = cw;
            #4;
            if (output_done !== 1'b0) begin
                pass_flag = 1'b0;
            end
            @(posedge clk);

            // C2: ST_LOAD (keep input_data stable)
            @(negedge clk);
            viterbi_enable = 1'b0;
            input_data     = cw;
            #4;
            if (output_done !== 1'b0) begin
                pass_flag = 1'b0;
            end
            @(posedge clk);

            // C3..C10: 8 cycles of ST_DECODE
            for (k = 0; k < 8; k = k + 1) begin
                @(negedge clk);
                viterbi_enable = 1'b0;
                input_data     = 16'h0000;
                #4;
                if (output_done !== 1'b0) begin
                    pass_flag = 1'b0;
                end
                if ((dut.u_acsu.sum_a0 == dut.u_acsu.sum_b0 && (k > 0 || dut.u_acsu.sum_a0 < 3'd4)) ||
                    (dut.u_acsu.sum_a1 == dut.u_acsu.sum_b1 && (k > 0 || dut.u_acsu.sum_a1 < 3'd4)) ||
                    (dut.u_acsu.sum_a2 == dut.u_acsu.sum_b2 && (k > 0 || dut.u_acsu.sum_a2 < 3'd4)) ||
                    (dut.u_acsu.sum_a3 == dut.u_acsu.sum_b3 && (k > 0 || dut.u_acsu.sum_a3 < 3'd4))) begin
                    acsu_tie_flag = 1'b1;
                end
                @(posedge clk);
            end

            // C11: ST_DONE (9 cycles after C1 posedge -> output_done must be 1)
            @(negedge clk);
            viterbi_enable = 1'b0;
            input_data     = 16'h0000;
            #4;
            if (output_done === 1'b1) begin
                done_seen = 1'b1;
            end else begin
                pass_flag = 1'b0;
            end
            if (output_data !== exp_out) begin
                pass_flag = 1'b0;
            end

            // Detect min_selector tie at C11
            min_pm = dut.u_acsu.pm_s00;
            if (dut.u_acsu.pm_s01 < min_pm) min_pm = dut.u_acsu.pm_s01;
            if (dut.u_acsu.pm_s10 < min_pm) min_pm = dut.u_acsu.pm_s10;
            if (dut.u_acsu.pm_s11 < min_pm) min_pm = dut.u_acsu.pm_s11;
            min_cnt = 0;
            if (dut.u_acsu.pm_s00 == min_pm) min_cnt = min_cnt + 1;
            if (dut.u_acsu.pm_s01 == min_pm) min_cnt = min_cnt + 1;
            if (dut.u_acsu.pm_s10 == min_pm) min_cnt = min_cnt + 1;
            if (dut.u_acsu.pm_s11 == min_pm) min_cnt = min_cnt + 1;
            if (min_cnt > 1) begin
                min_tie_flag = 1'b1;
            end

            if (!done_seen) begin
                pass_flag = 1'b0;
            end
            @(posedge clk);
        end
    endtask

    // Main test execution
    integer cyc;
    integer fd_in;
    integer fd_out;
    integer fd_err;
    integer scan_rc1;
    integer scan_rc2;
    integer i;
    reg [15:0] tmp_cw;
    reg [7:0]  tmp_msg;
    reg [7:0]  orig_msg;
    reg [15:0] corrupt_cw;
    reg [7:0]  exp_msg;
    reg        f_pass;
    reg        f_acsu_tie;
    reg        f_min_tie;
    reg        f_any_tie;
    reg  [4:0] err_weight;
    reg        recov_ok;
    integer    err_lines_read;
    integer    c_idx;
    reg        c_ok;

    initial begin
        // Initialize counters
        total_fail         = 0;
        ef52_pass          = 0;
        ef52_fail          = 0;
        clean_pass         = 0;
        clean_fail         = 0;
        err_pass           = 0;
        err_fail           = 0;
        err1_total         = 0;
        err1_pass          = 0;
        err1_recov         = 0;
        err2_total         = 0;
        err2_pass          = 0;
        err2_recov         = 0;
        tie_any_total      = 0;
        tie_any_recov      = 0;
        tie_any_1bit_total = 0;
        tie_any_1bit_recov = 0;
        tie_any_2bit_total = 0;
        tie_any_2bit_recov = 0;
        tie_min_total      = 0;
        tie_min_recov      = 0;
        tie_min_1bit_total = 0;
        tie_min_1bit_recov = 0;
        tie_min_2bit_total = 0;
        tie_min_2bit_recov = 0;
        corner_pass        = 0;
        corner_fail        = 0;
        instructor_pass    = 0;
        instructor_fail    = 0;

        // Setup isolated VCD dump for 16'hEF52 -> 8'h9A only
        $dumpfile("sim/viterbi_ef52.vcd");
        $dumpvars(0, tb_viterbi_top);
        $dumpoff;

        // -----------------------------------------------------------------
        // Group 1: Worked Example 16'hEF52 -> 8'h9A (C0..C12) with VCD
        // -----------------------------------------------------------------
        $display("=== GROUP 1: Worked Example 16'hEF52 -> 8'h9A (C0..C12) ===");
        rstn           = 1'b0;
        viterbi_enable = 1'b0;
        input_data     = 16'h0000;
        $dumpon;

        // C0: async reset active
        #4;
        log_ef52_cycle(0);
        if (output_done !== 1'b0 || output_data !== 8'h00 || dut.u_fsm.state !== 2'b00) begin
            $display("FAIL: EF52 C0 reset check failed");
            ef52_fail = ef52_fail + 1;
        end else begin
            ef52_pass = ef52_pass + 1;
        end
        @(posedge clk);

        // C1..C12
        for (cyc = 1; cyc <= 12; cyc = cyc + 1) begin
            @(negedge clk);
            rstn = 1'b1;
            if (cyc == 1) begin
                viterbi_enable = 1'b1;
                input_data     = 16'hEF52;
            end else if (cyc == 6) begin
                // Spurious enable + different data mid-decode (matches golden_results.json)
                viterbi_enable = 1'b1;
                input_data     = 16'hAAAA;
            end else if (cyc >= 2 && cyc <= 10) begin
                viterbi_enable = 1'b0;
                input_data     = 16'hEF52;
            end else begin
                viterbi_enable = 1'b0;
                input_data     = 16'h0000;
            end

            #4;
            log_ef52_cycle(cyc);
            if (cyc == 11) begin
                if (output_done !== 1'b1 || output_data !== 8'h9A) begin
                    $display("FAIL: EF52 C11 expected done=1 out=0x9A, got done=%0b out=0x%02X", output_done, output_data);
                    ef52_fail = ef52_fail + 1;
                end else begin
                    ef52_pass = ef52_pass + 1;
                end
            end else if (cyc == 12) begin
                if (output_done !== 1'b0 || output_data !== 8'h9A) begin
                    $display("FAIL: EF52 C12 expected done=0 out=0x9A, got done=%0b out=0x%02X", output_done, output_data);
                    ef52_fail = ef52_fail + 1;
                end else begin
                    ef52_pass = ef52_pass + 1;
                end
            end else begin
                if (output_done !== 1'b0) begin
                    $display("FAIL: EF52 C%0d expected done=0, got done=%0b", cyc, output_done);
                    ef52_fail = ef52_fail + 1;
                end else begin
                    ef52_pass = ef52_pass + 1;
                end
            end
            @(posedge clk);
        end
        #1;
        $dumpoff;

        // -----------------------------------------------------------------
        // Group 2: Clean Vectors from file (tb/output.txt & tb/input.txt)
        // -----------------------------------------------------------------
        $display("=== GROUP 2: Clean Frames (tb/output.txt -> tb/input.txt) ===");
        fd_out = $fopen("tb/output.txt", "r");
        fd_in  = $fopen("tb/input.txt", "r");
        if (fd_out == 0 || fd_in == 0) begin
            $display("FAIL: Cannot open tb/output.txt or tb/input.txt");
            $finish;
        end

        i = 0;
        while (!$feof(fd_out) || !$feof(fd_in)) begin
            scan_rc1 = $fscanf(fd_out, "%h\n", tmp_cw);
            scan_rc2 = $fscanf(fd_in,  "%h\n", tmp_msg);
            if (scan_rc1 == 1 && scan_rc2 == 1) begin
                clean_cw_mem[tmp_msg]  = tmp_cw;
                clean_exp_mem[tmp_msg] = tmp_msg;

                run_single_frame(tmp_cw, tmp_msg, f_pass, f_acsu_tie, f_min_tie);
                if (f_pass) begin
                    clean_pass = clean_pass + 1;
                end else begin
                    clean_fail = clean_fail + 1;
                    if (clean_fail <= 10) begin
                        $display("FAIL: Clean vector %0d cw=0x%04X exp=0x%02X got=0x%02X", i, tmp_cw, tmp_msg, output_data);
                    end
                end
                i = i + 1;
            end else if (scan_rc1 != scan_rc2) begin
                $display("FAIL: Line count mismatch between tb/output.txt and tb/input.txt at index %0d", i);
                clean_fail = clean_fail + 1;
            end
        end
        if (i == 0) begin
            $display("FAIL: No vectors read from tb/output.txt and tb/input.txt");
            clean_fail = clean_fail + 1;
        end
        $fclose(fd_out);
        $fclose(fd_in);

        // -----------------------------------------------------------------
        // Group 3: 34,816 Exhaustive Error Vectors (tb/error_vectors.txt)
        // -----------------------------------------------------------------
        $display("=== GROUP 3: 34,816 Exhaustive Error Frames (tb/error_vectors.txt) ===");
        fd_err = $fopen("tb/error_vectors.txt", "r");
        if (fd_err == 0) begin
            $display("FAIL: Cannot open tb/error_vectors.txt");
            $finish;
        end

        err_lines_read = 0;
        while (!$feof(fd_err)) begin
            scan_rc1 = $fscanf(fd_err, "%h %h %h\n", orig_msg, corrupt_cw, exp_msg);
            if (scan_rc1 == 3) begin
                err_lines_read = err_lines_read + 1;
                run_single_frame(corrupt_cw, exp_msg, f_pass, f_acsu_tie, f_min_tie);

                err_weight = popcount16(clean_cw_mem[orig_msg] ^ corrupt_cw);
                recov_ok   = (output_data === orig_msg);
                f_any_tie  = f_acsu_tie | f_min_tie;

                if (f_pass) begin
                    err_pass = err_pass + 1;
                end else begin
                    err_fail = err_fail + 1;
                    if (err_fail <= 10) begin
                        $display("FAIL: Error vector #%0d orig=0x%02X cw=0x%04X exp=0x%02X got=0x%02X",
                                 err_lines_read, orig_msg, corrupt_cw, exp_msg, output_data);
                    end
                end

                if (err_weight == 5'd1) begin
                    err1_total = err1_total + 1;
                    if (f_pass)   err1_pass  = err1_pass + 1;
                    if (recov_ok) err1_recov = err1_recov + 1;
                end else if (err_weight == 5'd2) begin
                    err2_total = err2_total + 1;
                    if (f_pass)   err2_pass  = err2_pass + 1;
                    if (recov_ok) err2_recov = err2_recov + 1;
                end

                if (f_any_tie) begin
                    tie_any_total = tie_any_total + 1;
                    if (recov_ok) tie_any_recov = tie_any_recov + 1;
                    if (err_weight == 5'd1) begin
                        tie_any_1bit_total = tie_any_1bit_total + 1;
                        if (recov_ok) tie_any_1bit_recov = tie_any_1bit_recov + 1;
                    end else if (err_weight == 5'd2) begin
                        tie_any_2bit_total = tie_any_2bit_total + 1;
                        if (recov_ok) tie_any_2bit_recov = tie_any_2bit_recov + 1;
                    end
                end

                if (f_min_tie) begin
                    tie_min_total = tie_min_total + 1;
                    if (recov_ok) tie_min_recov = tie_min_recov + 1;
                    if (err_weight == 5'd1) begin
                        tie_min_1bit_total = tie_min_1bit_total + 1;
                        if (recov_ok) tie_min_1bit_recov = tie_min_1bit_recov + 1;
                    end else if (err_weight == 5'd2) begin
                        tie_min_2bit_total = tie_min_2bit_total + 1;
                        if (recov_ok) tie_min_2bit_recov = tie_min_2bit_recov + 1;
                    end
                end
            end
        end
        $fclose(fd_err);

        if (err_lines_read != 34816) begin
            $display("FAIL: Expected 34816 error vectors, read %0d", err_lines_read);
            err_fail = err_fail + 1;
        end

        // -----------------------------------------------------------------
        // Group 4: 4 Control Corner Cases + Directed Tie-Break 16'hFFFF
        // -----------------------------------------------------------------
        $display("=== GROUP 4: Control Corner Cases & Directed Tie-Break ===");

        // Corner 1: Async rstn=0 mid-ST_DECODE + recovery on next frame
        c_ok = 1'b1;
        @(negedge clk);
        rstn = 1'b1; viterbi_enable = 1'b1; input_data = 16'hEF52;
        @(posedge clk);
        @(negedge clk);
        viterbi_enable = 1'b0; input_data = 16'hEF52;
        @(posedge clk);
        for (c_idx = 0; c_idx < 3; c_idx = c_idx + 1) begin
            @(negedge clk);
            @(posedge clk);
        end
        // Mid-cycle async reset
        #2;
        rstn = 1'b0;
        #1;
        if (output_done !== 1'b0 || output_data !== 8'h00 || dut.u_fsm.state !== 2'b00 ||
            dut.u_acsu.pm_s00 !== 3'd0 || dut.u_acsu.pm_s01 !== 3'd0 ||
            dut.u_acsu.pm_s10 !== 3'd0 || dut.u_acsu.pm_s11 !== 3'd0 ||
            dut.u_smu.h00 !== 6'd0 || dut.u_smu.h01 !== 6'd0 ||
            dut.u_smu.h10 !== 6'd0 || dut.u_smu.h11 !== 6'd0) begin
            $display("FAIL: Corner 1 async reset mid-ST_DECODE did not clear state immediately");
            c_ok = 1'b0;
        end
        @(posedge clk);
        @(negedge clk);
        rstn = 1'b1;
        @(posedge clk);
        // Verify clean recovery with 16'hDAAA -> 8'hFF
        run_single_frame(16'hDAAA, 8'hFF, f_pass, f_acsu_tie, f_min_tie);
        if (!f_pass) begin
            $display("FAIL: Corner 1 recovery frame 16'hDAAA -> 8'hFF failed");
            c_ok = 1'b0;
        end
        if (c_ok) corner_pass = corner_pass + 1; else corner_fail = corner_fail + 1;

        // Corner 2: viterbi_enable=1 while busy + input_data changing after C2
        c_ok = 1'b1;
        @(negedge clk);
        rstn = 1'b1; viterbi_enable = 1'b1; input_data = 16'hEF52;
        @(posedge clk); // C1 end
        @(negedge clk);
        viterbi_enable = 1'b1; input_data = 16'hEF52; // C2 (ST_LOAD): enable=1 ignored, input_data still EF52
        @(posedge clk); // C2 end
        for (c_idx = 3; c_idx <= 10; c_idx = c_idx + 1) begin
            @(negedge clk);
            viterbi_enable = 1'b1;
            input_data     = (c_idx[0]) ? 16'hAAAA : 16'h5555;
            #4;
            if (output_done !== 1'b0) c_ok = 1'b0;
            @(posedge clk);
        end
        @(negedge clk);
        viterbi_enable = 1'b0; input_data = 16'h1234;
        #4;
        if (output_done !== 1'b1 || output_data !== 8'h9A) begin
            $display("FAIL: Corner 2 busy enable / data change failed (done=%0b out=0x%02X)", output_done, output_data);
            c_ok = 1'b0;
        end
        @(posedge clk); // C11 end -> ST_IDLE
        if (c_ok) corner_pass = corner_pass + 1; else corner_fail = corner_fail + 1;

        // Corner 3: viterbi_enable held high continuously across 3 frames (II = 11 cycles)
        c_ok = 1'b1;
        for (c_idx = 0; c_idx < 3; c_idx = c_idx + 1) begin
            if (c_idx == 0) begin
                tmp_cw  = 16'hEF52; tmp_msg = 8'h9A;
            end else if (c_idx == 1) begin
                tmp_cw  = 16'hDAAA; tmp_msg = 8'hFF;
            end else begin
                tmp_cw  = 16'h0000; tmp_msg = 8'h00;
            end
            // Cycle 1: ST_IDLE -> ST_LOAD
            @(negedge clk);
            viterbi_enable = 1'b1;
            input_data     = tmp_cw;
            #4;
            if (output_done !== 1'b0 || dut.u_fsm.state !== 2'b00) c_ok = 1'b0;
            @(posedge clk);
            // Cycle 2: ST_LOAD -> ST_DECODE
            @(negedge clk);
            viterbi_enable = 1'b1;
            input_data     = tmp_cw;
            #4;
            if (output_done !== 1'b0 || dut.u_fsm.state !== 2'b01) c_ok = 1'b0;
            @(posedge clk);
            // Cycles 3..10: ST_DECODE
            for (cyc = 0; cyc < 8; cyc = cyc + 1) begin
                @(negedge clk);
                viterbi_enable = 1'b1;
                input_data     = 16'h5A5A;
                #4;
                if (output_done !== 1'b0 || dut.u_fsm.state !== 2'b10) c_ok = 1'b0;
                @(posedge clk);
            end
            // Cycle 11: ST_DONE -> ST_IDLE (enable=1 at ST_DONE must be ignored)
            @(negedge clk);
            viterbi_enable = 1'b1;
            input_data     = 16'hFFFF;
            #4;
            if (output_done !== 1'b1 || output_data !== tmp_msg || dut.u_fsm.state !== 2'b11) begin
                $display("FAIL: Corner 3 frame %0d expected done=1 out=0x%02X, got done=%0b out=0x%02X",
                         c_idx, tmp_msg, output_done, output_data);
                c_ok = 1'b0;
            end
            @(posedge clk);
        end
        @(negedge clk);
        viterbi_enable = 1'b0;
        input_data     = 16'h0000;
        @(posedge clk);
        if (c_ok) corner_pass = corner_pass + 1; else corner_fail = corner_fail + 1;

        // Corner 4: Two back-to-back frames separated by exact 11 cycles (C1 and C12)
        c_ok = 1'b1;
        // Frame 1: 16'hEF52 -> 8'h9A
        run_single_frame(16'hEF52, 8'h9A, f_pass, f_acsu_tie, f_min_tie);
        if (!f_pass) c_ok = 1'b0;
        // Immediately on next cycle (C12, 11 cycles after C1): Frame 2: 16'hDAAA -> 8'hFF
        run_single_frame(16'hDAAA, 8'hFF, f_pass, f_acsu_tie, f_min_tie);
        if (!f_pass) c_ok = 1'b0;
        if (!c_ok) $display("FAIL: Corner 4 back-to-back 11-cycle II failed");
        if (c_ok) corner_pass = corner_pass + 1; else corner_fail = corner_fail + 1;

        // Extra directed TC-05 tie-break check: 16'hFFFF -> 8'h92
        run_single_frame(16'hFFFF, 8'h92, f_pass, f_acsu_tie, f_min_tie);
        if (f_pass) corner_pass = corner_pass + 1; else begin
            $display("FAIL: Directed tie-break 16'hFFFF -> 8'h92 failed (got 0x%02X)", output_data);
            corner_fail = corner_fail + 1;
        end

        // Corner 5: Async rstn=0 mid-ST_LOAD (covers FSM transition ST_LOAD -> ST_IDLE) + recovery
        c_ok = 1'b1;
        @(negedge clk);
        rstn = 1'b1; viterbi_enable = 1'b1; input_data = 16'hEF52;
        @(posedge clk); // enters ST_LOAD
        #2;
        if (dut.u_fsm.state !== 2'b01 || dut.u_fsm.init !== 1'b1) begin
            $display("FAIL: Corner 5 did not enter ST_LOAD before async reset");
            c_ok = 1'b0;
        end
        rstn = 1'b0;
        #1;
        if (output_done !== 1'b0 || output_data !== 8'h00 ||
            dut.u_fsm.state !== 2'b00 || dut.u_fsm.init !== 1'b0) begin
            $display("FAIL: Corner 5 async reset in ST_LOAD did not return to ST_IDLE");
            c_ok = 1'b0;
        end
        @(posedge clk);
        @(negedge clk);
        rstn = 1'b1; viterbi_enable = 1'b0; input_data = 16'h0000;
        @(posedge clk);
        run_single_frame(16'hEF52, 8'h9A, f_pass, f_acsu_tie, f_min_tie);
        if (!f_pass) begin
            $display("FAIL: Corner 5 recovery frame 16'hEF52 -> 8'h9A failed");
            c_ok = 1'b0;
        end
        if (c_ok) corner_pass = corner_pass + 1; else corner_fail = corner_fail + 1;

        // -----------------------------------------------------------------
        // Group 5: Instructor vectors (binary, decoder input -> expected output)
        // -----------------------------------------------------------------
        $display("=== GROUP 5: Instructor Test Vectors ===");
        fd_in  = $fopen("tb/instructor/input.txt", "r");
        fd_out = $fopen("tb/instructor/output.txt", "r");
        if (fd_in == 0 || fd_out == 0) begin
            $display("FAIL: Cannot open instructor vectors in tb/instructor/");
            $finish;
        end
        for (i = 1; i <= INSTRUCTOR_COUNT; i = i + 1) begin
            scan_rc1 = $fscanf(fd_in, "%b\n", tmp_cw);
            scan_rc2 = $fscanf(fd_out, "%b\n", tmp_msg);
            if (scan_rc1 != 1 || scan_rc2 != 1) begin
                $display("FAIL: Missing or invalid instructor vector %0d", i);
                $finish;
            end
            run_single_frame(tmp_cw, tmp_msg, f_pass, f_acsu_tie, f_min_tie);
            if (f_pass) begin
                instructor_pass = instructor_pass + 1;
            end else begin
                instructor_fail = instructor_fail + 1;
                if (instructor_fail <= 10)
                    $display("FAIL: Instructor vector %0d cw=0x%04X exp=0x%02X got=0x%02X",
                             i, tmp_cw, tmp_msg, output_data);
            end
        end
        if (!$feof(fd_in) || !$feof(fd_out)) begin
            $display("FAIL: Extra instructor data after vector %0d", INSTRUCTOR_COUNT);
            $finish;
        end
        $fclose(fd_in);
        $fclose(fd_out);

        // -----------------------------------------------------------------
        // Final Summary
        // -----------------------------------------------------------------
        total_fail = ef52_fail + clean_fail + err_fail + corner_fail + instructor_fail;

        $display("");
        $display("=================== TEST SUMMARY ===================");
        $display("Group 1 (EF52 C0..C12):      PASS=%0d  FAIL=%0d", ef52_pass, ef52_fail);
        $display("Group 2 (256 Clean):         PASS=%0d  FAIL=%0d", clean_pass, clean_fail);
        $display("Group 3 (34816 Error):       PASS=%0d  FAIL=%0d", err_pass, err_fail);
        $display("  - 1-bit error (4096):      PASS=%0d/%0d  OrigRecov=%0d/%0d (%0.2f%%)",
                 err1_pass, err1_total, err1_recov, err1_total, (100.0 * err1_recov) / err1_total);
        $display("  - 2-bit error (30720):     PASS=%0d/%0d  OrigRecov=%0d/%0d (%0.2f%%)",
                 err2_pass, err2_total, err2_recov, err2_total, (100.0 * err2_recov) / err2_total);
        $display("  - Any-tie (ACSU|Min):      OrigRecov=%0d/%0d (%0.2f%%)  [1b=%0d/%0d, 2b=%0d/%0d]",
                 tie_any_recov, tie_any_total, (100.0 * tie_any_recov) / tie_any_total,
                 tie_any_1bit_recov, tie_any_1bit_total, tie_any_2bit_recov, tie_any_2bit_total);
        $display("  - Min-tie (Min_Selector):  OrigRecov=%0d/%0d (%0.2f%%)  [1b=%0d/%0d, 2b=%0d/%0d]",
                 tie_min_recov, tie_min_total, (100.0 * tie_min_recov) / tie_min_total,
                 tie_min_1bit_recov, tie_min_1bit_total, tie_min_2bit_recov, tie_min_2bit_total);
        $display("Group 4 (Corners + FFFF):    PASS=%0d  FAIL=%0d", corner_pass, corner_fail);
        $display("Group 5 (Instructor):        PASS=%0d  FAIL=%0d", instructor_pass, instructor_fail);
        $display("TOTAL FAIL: %0d", total_fail);
        $display("====================================================");
        if (total_fail == 0) begin
            $display("ALL TESTS PASSED");
        end else begin
            $display("TESTS FAILED");
        end
        $finish;
    end

endmodule
