module tb_smu_re;

    reg        clk;
    reg        rstn;
    reg        init;
    reg        en;
    reg  [3:0] surv_dec;
    wire [7:0] hist_s00;
    wire [7:0] hist_s01;
    wire [7:0] hist_s10;
    wire [7:0] hist_s11;

    smu_re dut (
        .clk      (clk),
        .rstn     (rstn),
        .init     (init),
        .en       (en),
        .surv_dec (surv_dec),
        .hist_s00 (hist_s00),
        .hist_s01 (hist_s01),
        .hist_s10 (hist_s10),
        .hist_s11 (hist_s11)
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

    task check_hist;
        input [8*24-1:0] label;
        input [7:0]      e0;
        input [7:0]      e1;
        input [7:0]      e2;
        input [7:0]      e3;
        begin
            if (hist_s00 === e0 && hist_s01 === e1 && hist_s10 === e2 && hist_s11 === e3) begin
                pass_cnt = pass_cnt + 1;
            end else begin
                fail_cnt = fail_cnt + 1;
                $display("FAIL [%0s] hist got=[%02X,%02X,%02X,%02X] exp=[%02X,%02X,%02X,%02X]",
                         label, hist_s00, hist_s01, hist_s10, hist_s11, e0, e1, e2, e3);
            end
        end
    endtask

    task step_ef52;
        input [8*24-1:0] label;
        input [3:0]      sdec;
        input [7:0]      e0;
        input [7:0]      e1;
        input [7:0]      e2;
        input [7:0]      e3;
        begin
            @(negedge clk);
            init     = 1'b0;
            en       = 1'b1;
            surv_dec = sdec;
            @(posedge clk);
            #1;
            check_hist(label, e0, e1, e2, e3);
        end
    endtask

    integer p;
    reg [7:0] ref0, ref1, ref2, ref3;
    reg [7:0] nxt0, nxt1, nxt2, nxt3;
    reg [3:0] pat;

    initial begin
        pass_cnt = 0;
        fail_cnt = 0;

        $display("=== UNIT TB: smu_re ===");

        // T1: Async reset
        rstn     = 1'b0;
        init     = 1'b0;
        en       = 1'b0;
        surv_dec = 4'b0000;
        #1;
        check_hist("T1_async_reset", 8'h00, 8'h02, 8'h01, 8'h03);
        @(posedge clk);

        // T2: Init + exact 8-step 16'hEF52 sequence
        @(negedge clk);
        rstn = 1'b1; init = 1'b1; en = 1'b0;
        @(posedge clk);
        #1;
        check_hist("T2_init", 8'h00, 8'h02, 8'h01, 8'h03);

        step_ef52("T2_EF52_s0", 4'b0000, 8'h00, 8'h02, 8'h01, 8'h03);
        step_ef52("T2_EF52_s1", 4'b0000, 8'h00, 8'h02, 8'h01, 8'h03);
        step_ef52("T2_EF52_s2", 4'b1111, 8'h04, 8'h06, 8'h05, 8'h07);
        step_ef52("T2_EF52_s3", 4'b0000, 8'h08, 8'h0A, 8'h09, 8'h0B);
        step_ef52("T2_EF52_s4", 4'b0000, 8'h10, 8'h12, 8'h11, 8'h13);
        step_ef52("T2_EF52_s5", 4'b1111, 8'h24, 8'h26, 8'h25, 8'h27);
        step_ef52("T2_EF52_s6", 4'b1111, 8'h4C, 8'h4E, 8'h4D, 8'h4F);
        step_ef52("T2_EF52_s7", 4'b0000, 8'h98, 8'h9A, 8'h99, 8'h9B);

        // T4: Hold when init=0, en=0 while surv_dec toggles
        @(negedge clk);
        init = 1'b0; en = 1'b0; surv_dec = 4'b1111;
        @(posedge clk);
        #1;
        check_hist("T4_hold", 8'h98, 8'h9A, 8'h99, 8'h9B);

        // T3: Sweep all 16 surv_dec patterns (4'h0..4'hF) against Table 3.12
        ref0 = hist_s00; ref1 = hist_s01; ref2 = hist_s10; ref3 = hist_s11;
        for (p = 0; p < 16; p = p + 1) begin
            if (hist_s00 !== ref0 || hist_s01 !== ref1 || hist_s10 !== ref2 || hist_s11 !== ref3) begin
                fail_cnt = fail_cnt + 1;
            end
            pat  = p[3:0];
            nxt0 = {pat[0] ? ref1[6:0] : ref0[6:0], 1'b0};
            nxt1 = {pat[1] ? ref3[6:0] : ref2[6:0], 1'b0};
            nxt2 = {pat[2] ? ref1[6:0] : ref0[6:0], 1'b1};
            nxt3 = {pat[3] ? ref3[6:0] : ref2[6:0], 1'b1};
            @(negedge clk);
            init = 1'b0; en = 1'b1; surv_dec = pat;
            @(posedge clk);
            #1;
            check_hist("T3_sweep_16", nxt0, nxt1, nxt2, nxt3);
            ref0 = nxt0; ref1 = nxt1; ref2 = nxt2; ref3 = nxt3;
        end

        // T5: Priority init > en (clears non-zero histories to state-implicit LSBs)
        @(negedge clk);
        init = 1'b1; en = 1'b1; surv_dec = 4'b1010;
        @(posedge clk);
        #1;
        check_hist("T5_init_over_en", 8'h00, 8'h02, 8'h01, 8'h03);

        // T6: Async reset mid-cycle while en=1
        step_ef52("T6_pre_reset", 4'b1111, 8'h04, 8'h06, 8'h05, 8'h07);
        @(negedge clk);
        init = 1'b0; en = 1'b1; surv_dec = 4'b0101;
        #2;
        rstn = 1'b0;
        #1;
        check_hist("T6_async_mid_en", 8'h00, 8'h02, 8'h01, 8'h03);

        $display("SUMMARY smu_re: PASS=%0d TOTAL FAIL: %0d", pass_cnt, fail_cnt);
        if (fail_cnt == 0) begin
            $display("ALL TESTS PASSED");
        end else begin
            $display("TESTS FAILED");
        end
        $finish;
    end

endmodule
