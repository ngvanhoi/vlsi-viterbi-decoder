module tb_acsu;

    reg        clk;
    reg        rstn;
    reg        init;
    reg        en;
    reg  [1:0] bm_00;
    reg  [1:0] bm_01;
    reg  [1:0] bm_10;
    reg  [1:0] bm_11;
    wire [3:0] surv_dec;
    wire [4:0] pm_s00;
    wire [4:0] pm_s01;
    wire [4:0] pm_s10;
    wire [4:0] pm_s11;

    acsu dut (
        .clk      (clk),
        .rstn     (rstn),
        .init     (init),
        .en       (en),
        .bm_00    (bm_00),
        .bm_01    (bm_01),
        .bm_10    (bm_10),
        .bm_11    (bm_11),
        .surv_dec (surv_dec),
        .pm_s00   (pm_s00),
        .pm_s01   (pm_s01),
        .pm_s10   (pm_s10),
        .pm_s11   (pm_s11)
    );

    initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
    end

    integer sim_cycles;
    initial begin
        sim_cycles = 0;
        forever begin
            @(posedge clk);
            sim_cycles = sim_cycles + 1;
            if (sim_cycles >= 5000) begin
                $display("FAIL: WATCHDOG TIMEOUT at cycle %0d", sim_cycles);
                $finish;
            end
        end
    end

    integer pass_cnt;
    integer fail_cnt;
    reg [3:0] seen_lt;
    reg [3:0] seen_eq;
    reg [3:0] seen_gt;

    task check_pm;
        input [8*24-1:0] label;
        input [4:0]      e0;
        input [4:0]      e1;
        input [4:0]      e2;
        input [4:0]      e3;
        begin
            if (pm_s00 === e0 && pm_s01 === e1 && pm_s10 === e2 && pm_s11 === e3) begin
                pass_cnt = pass_cnt + 1;
            end else begin
                fail_cnt = fail_cnt + 1;
                $display("FAIL [%0s] pm got=[%0d,%0d,%0d,%0d] exp=[%0d,%0d,%0d,%0d]",
                         label, pm_s00, pm_s01, pm_s10, pm_s11, e0, e1, e2, e3);
            end
        end
    endtask

    task record_cmp_coverage;
        begin
            if (dut.sum_a0 <  dut.sum_b0) seen_lt[0] = 1'b1;
            if (dut.sum_a0 == dut.sum_b0) seen_eq[0] = 1'b1;
            if (dut.sum_a0 >  dut.sum_b0) seen_gt[0] = 1'b1;

            if (dut.sum_a1 <  dut.sum_b1) seen_lt[1] = 1'b1;
            if (dut.sum_a1 == dut.sum_b1) seen_eq[1] = 1'b1;
            if (dut.sum_a1 >  dut.sum_b1) seen_gt[1] = 1'b1;

            if (dut.sum_a2 <  dut.sum_b2) seen_lt[2] = 1'b1;
            if (dut.sum_a2 == dut.sum_b2) seen_eq[2] = 1'b1;
            if (dut.sum_a2 >  dut.sum_b2) seen_gt[2] = 1'b1;

            if (dut.sum_a3 <  dut.sum_b3) seen_lt[3] = 1'b1;
            if (dut.sum_a3 == dut.sum_b3) seen_eq[3] = 1'b1;
            if (dut.sum_a3 >  dut.sum_b3) seen_gt[3] = 1'b1;
        end
    endtask

    task step_en;
        input [8*24-1:0] label;
        input [1:0]      i00;
        input [1:0]      i01;
        input [1:0]      i10;
        input [1:0]      i11;
        input [3:0]      exp_surv;
        input [4:0]      e0;
        input [4:0]      e1;
        input [4:0]      e2;
        input [4:0]      e3;
        begin
            @(negedge clk);
            init  = 1'b0;
            en    = 1'b1;
            bm_00 = i00;
            bm_01 = i01;
            bm_10 = i10;
            bm_11 = i11;
            #4;
            record_cmp_coverage();
            if (surv_dec === exp_surv) begin
                pass_cnt = pass_cnt + 1;
            end else begin
                fail_cnt = fail_cnt + 1;
                $display("FAIL [%0s] surv_dec got=%04b exp=%04b", label, surv_dec, exp_surv);
            end
            @(posedge clk);
            #1;
            check_pm(label, e0, e1, e2, e3);
        end
    endtask

    initial begin
        pass_cnt = 0;
        fail_cnt = 0;
        seen_lt  = 4'b0000;
        seen_eq  = 4'b0000;
        seen_gt  = 4'b0000;

        $display("=== UNIT TB: acsu ===");

        // T1: Async reset
        rstn  = 1'b0;
        init  = 1'b0;
        en    = 1'b0;
        bm_00 = 2'd0;
        bm_01 = 2'd0;
        bm_10 = 2'd0;
        bm_11 = 2'd0;
        #1;
        check_pm("T1_async_reset", 5'd0, 5'd0, 5'd0, 5'd0);
        @(posedge clk);

        // T2: init=1 loads [0, 16, 16, 16]
        @(negedge clk);
        rstn = 1'b1;
        init = 1'b1;
        en   = 1'b0;
        @(posedge clk);
        #1;
        check_pm("T2_init", 5'd0, 5'd16, 5'd16, 5'd16);

        // T4 (early): hold when init=0, en=0 even as bm changes
        @(negedge clk);
        init  = 1'b0;
        en    = 1'b0;
        bm_00 = 2'd2; bm_01 = 2'd1; bm_10 = 2'd1; bm_11 = 2'd0;
        @(posedge clk);
        #1;
        check_pm("T4_hold_after_init", 5'd0, 5'd16, 5'd16, 5'd16);

        // T5: Full 8-step 16'hEF52 sequence (max sum 19 <= 31 at step 1)
        step_en("T5_EF52_s0", 2'd2, 2'd1, 2'd1, 2'd0, 4'b0000, 5'd2, 5'd17, 5'd0, 5'd17);
        // Check max intermediate sum = 19 at step 1 before posedge
        @(negedge clk);
        init = 1'b0; en = 1'b1;
        bm_00 = 2'd1; bm_01 = 2'd2; bm_10 = 2'd0; bm_11 = 2'd1;
        #4;
        record_cmp_coverage();
        if (dut.sum_b1 === 5'd19 && surv_dec === 4'b0000) begin
            pass_cnt = pass_cnt + 1;
        end else begin
            fail_cnt = fail_cnt + 1;
            $display("FAIL [T5_EF52_s1_max19] sum_b1=%0d surv=%04b", dut.sum_b1, surv_dec);
        end
        @(posedge clk);
        #1;
        check_pm("T5_EF52_s1", 5'd3, 5'd0, 5'd3, 5'd2);

        step_en("T5_EF52_s2", 2'd2, 2'd1, 2'd1, 2'd0, 4'b1111, 5'd0, 5'd3, 5'd2, 5'd3);
        step_en("T5_EF52_s3", 2'd2, 2'd1, 2'd1, 2'd0, 4'b0000, 5'd2, 5'd3, 5'd0, 5'd3);
        step_en("T5_EF52_s4", 2'd1, 2'd0, 2'd2, 2'd1, 4'b0000, 5'd3, 5'd2, 5'd3, 5'd0);
        step_en("T5_EF52_s5", 2'd1, 2'd0, 2'd2, 2'd1, 4'b1111, 5'd3, 5'd0, 5'd3, 5'd2);
        step_en("T5_EF52_s6", 2'd0, 2'd1, 2'd1, 2'd2, 4'b1111, 5'd2, 5'd3, 5'd0, 5'd3);
        step_en("T5_EF52_s7", 2'd1, 2'd2, 2'd0, 2'd1, 4'b0000, 5'd3, 5'd0, 5'd3, 5'd2);

        // T4: Hold after decode with changing BM
        @(negedge clk);
        init = 1'b0; en = 1'b0;
        bm_00 = 2'd2; bm_01 = 2'd2; bm_10 = 2'd2; bm_11 = 2'd2;
        @(posedge clk);
        #1;
        check_pm("T4_hold_after_dec", 5'd3, 5'd0, 5'd3, 5'd2);

        // T3: Priority init > en when both init=1 and en=1
        @(negedge clk);
        init = 1'b1; en = 1'b1;
        bm_00 = 2'd2; bm_01 = 2'd1; bm_10 = 2'd1; bm_11 = 2'd0;
        @(posedge clk);
        #1;
        check_pm("T3_init_over_en", 5'd0, 5'd16, 5'd16, 5'd16);

        // T6: Directed <, ==, > across all 4 ACS nodes
        // From [0,16,16,16] + rx=00 -> [0,17,2,17] (lt:0,2; eq:1,3)
        step_en("T6_stepA", 2'd0, 2'd1, 2'd1, 2'd2, 4'b0000, 5'd0, 5'd17, 5'd2, 5'd17);
        // From [0,17,2,17] + rx=01 -> [1,4,1,2] (lt:0,1,2,3)
        step_en("T6_stepB", 2'd1, 2'd0, 2'd2, 2'd1, 4'b0000, 5'd1, 5'd4, 5'd1, 5'd2);
        // From [1,4,1,2] + rx=10 -> [2,1,2,2] (gt:3)
        step_en("T6_stepC", 2'd1, 2'd2, 2'd0, 2'd1, 4'b1000, 5'd2, 5'd1, 5'd2, 5'd2);
        // From [2,1,2,2] + rx=11 -> [1,3,2,3] (gt:0; eq:1,3)
        step_en("T6_stepD", 2'd2, 2'd1, 2'd1, 2'd0, 4'b0001, 5'd1, 5'd3, 5'd2, 5'd3);
        // From [1,3,2,3] + rx=11 -> [3,3,1,3] (eq:0)
        step_en("T6_stepE", 2'd2, 2'd1, 2'd1, 2'd0, 4'b0000, 5'd3, 5'd3, 5'd1, 5'd3);
        // From [3,3,1,3] + rx=01 -> [4,3,4,1] (eq:0,1,2; lt:3)
        step_en("T6_stepF", 2'd1, 2'd0, 2'd2, 2'd1, 4'b0000, 5'd4, 5'd3, 5'd4, 5'd1);
        // From [4,3,4,1] + rx=01 -> [4,1,4,3] (gt:0,1,2,3)
        step_en("T6_stepG", 2'd1, 2'd0, 2'd2, 2'd1, 4'b1111, 5'd4, 5'd1, 5'd4, 5'd3);

        if (seen_lt === 4'b1111 && seen_eq === 4'b1111 && seen_gt === 4'b1111) begin
            pass_cnt = pass_cnt + 1;
            $display("PASS [T6_all_cmp_modes] lt=%04b eq=%04b gt=%04b", seen_lt, seen_eq, seen_gt);
        end else begin
            fail_cnt = fail_cnt + 1;
            $display("FAIL [T6_all_cmp_modes] lt=%04b eq=%04b gt=%04b", seen_lt, seen_eq, seen_gt);
        end

        // T7: Async reset mid-cycle while en=1
        @(negedge clk);
        init = 1'b0; en = 1'b1;
        #2;
        rstn = 1'b0;
        #1;
        check_pm("T7_async_mid_en", 5'd0, 5'd0, 5'd0, 5'd0);

        $display("SUMMARY acsu: PASS=%0d TOTAL FAIL: %0d", pass_cnt, fail_cnt);
        if (fail_cnt == 0) begin
            $display("ALL TESTS PASSED");
        end else begin
            $display("TESTS FAILED");
        end
        $finish;
    end

endmodule
