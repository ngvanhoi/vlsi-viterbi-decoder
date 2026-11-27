module tb_fsm_controller;

    reg         clk;
    reg         rstn;
    reg         viterbi_enable;
    reg  [15:0] input_data;
    wire        output_done;
    wire        init;
    wire        en;
    wire [1:0]  rx_pair;

    fsm_controller dut (
        .clk            (clk),
        .rstn           (rstn),
        .viterbi_enable (viterbi_enable),
        .input_data     (input_data),
        .output_done    (output_done),
        .init           (init),
        .en             (en),
        .rx_pair        (rx_pair)
    );

    localparam [1:0] ST_IDLE   = 2'b00;
    localparam [1:0] ST_LOAD   = 2'b01;
    localparam [1:0] ST_DECODE = 2'b10;
    localparam [1:0] ST_DONE   = 2'b11;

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

    task check_fsm;
        input [8*20-1:0] label;
        input [1:0]      exp_state;
        input            exp_done;
        input            exp_init;
        input            exp_en;
        input [2:0]      exp_cnt;
        input [1:0]      exp_rx;
        begin
            if (dut.state === exp_state && output_done === exp_done &&
                init === exp_init && en === exp_en &&
                dut.step_cnt === exp_cnt && rx_pair === exp_rx) begin
                pass_cnt = pass_cnt + 1;
            end else begin
                fail_cnt = fail_cnt + 1;
                $display("FAIL [%0s] st=%02b(exp %02b) done=%0b(%0b) init=%0b(%0b) en=%0b(%0b) cnt=%0d(%0d) rx=%02b(%02b)",
                         label, dut.state, exp_state, output_done, exp_done,
                         init, exp_init, en, exp_en, dut.step_cnt, exp_cnt, rx_pair, exp_rx);
            end
        end
    endtask

    integer k;
    reg [15:0] frame_ef52;
    reg [15:0] frame_daaa;

    initial begin
        pass_cnt   = 0;
        fail_cnt   = 0;
        frame_ef52 = 16'hEF52;
        frame_daaa = 16'hDAAA;

        $display("=== UNIT TB: fsm_controller ===");

        // T1: Async reset
        rstn           = 1'b0;
        viterbi_enable = 1'b0;
        input_data     = 16'hFFFF;
        #1;
        check_fsm("T1_async_reset", ST_IDLE, 1'b0, 1'b0, 1'b0, 3'd0, 2'b00);
        if (dut.in_shift_reg === 16'h0000) pass_cnt = pass_cnt + 1;
        else begin fail_cnt = fail_cnt + 1; $display("FAIL [T1_shift_reset]"); end
        @(posedge clk);

        // T2: Idle hold for 3 cycles with viterbi_enable=0
        for (k = 0; k < 3; k = k + 1) begin
            @(negedge clk);
            rstn = 1'b1; viterbi_enable = 1'b0; input_data = 16'h1234;
            #4;
            check_fsm("T2_idle_hold", ST_IDLE, 1'b0, 1'b0, 1'b0, 3'd0, 2'b00);
            @(posedge clk);
        end

        // T3 + T4: Full 16'hEF52 frame with busy enable=1 and input_data changes after ST_LOAD
        // C1: IDLE -> LOAD
        @(negedge clk);
        viterbi_enable = 1'b1; input_data = frame_ef52;
        #4;
        check_fsm("T3_C1_idle_en", ST_IDLE, 1'b0, 1'b0, 1'b0, 3'd0, 2'b00);
        @(posedge clk);

        // C2: ST_LOAD (init=1), busy viterbi_enable=1 must be ignored
        @(negedge clk);
        viterbi_enable = 1'b1; input_data = frame_ef52;
        #4;
        check_fsm("T3_C2_load", ST_LOAD, 1'b0, 1'b1, 1'b0, 3'd0, 2'b00);
        @(posedge clk);

        // C3..C10: 8 DECODE cycles (change input_data and pulse viterbi_enable=1 mid-decode)
        for (k = 0; k < 8; k = k + 1) begin
            @(negedge clk);
            viterbi_enable = (k == 3) ? 1'b1 : 1'b0;
            input_data     = 16'hAAAA;
            #4;
            check_fsm("T3_decode", ST_DECODE, 1'b0, 1'b0, 1'b1, k[2:0],
                      frame_ef52[15 - 2*k -: 2]);
            @(posedge clk);
        end

        // C11: ST_DONE (keep viterbi_enable=1 to verify DONE->IDLE always executes)
        @(negedge clk);
        viterbi_enable = 1'b1; input_data = frame_daaa;
        #4;
        check_fsm("T3_C11_done", ST_DONE, 1'b1, 1'b0, 1'b0, 3'd0, 2'b00);
        @(posedge clk);

        // T5: C12 returns to ST_IDLE; since viterbi_enable=1 is still asserted, launches frame_daaa immediately (11-cycle II)
        @(negedge clk);
        viterbi_enable = 1'b1; input_data = frame_daaa;
        #4;
        check_fsm("T5_C12_idle_rearm", ST_IDLE, 1'b0, 1'b0, 1'b0, 3'd0, 2'b00);
        @(posedge clk);

        @(negedge clk);
        viterbi_enable = 1'b0; input_data = frame_daaa;
        #4;
        check_fsm("T5_load2", ST_LOAD, 1'b0, 1'b1, 1'b0, 3'd0, 2'b00);
        @(posedge clk);

        for (k = 0; k < 8; k = k + 1) begin
            @(negedge clk);
            input_data = 16'h0000;
            #4;
            check_fsm("T5_decode2", ST_DECODE, 1'b0, 1'b0, 1'b1, k[2:0],
                      frame_daaa[15 - 2*k -: 2]);
            @(posedge clk);
        end

        @(negedge clk);
        #4;
        check_fsm("T5_done2", ST_DONE, 1'b1, 1'b0, 1'b0, 3'd0, 2'b00);
        @(posedge clk);

        // T6: Async reset mid-ST_DECODE + clean recovery
        @(negedge clk);
        viterbi_enable = 1'b1; input_data = frame_ef52;
        @(posedge clk);
        @(negedge clk);
        viterbi_enable = 1'b0; input_data = frame_ef52;
        @(posedge clk);
        for (k = 0; k < 3; k = k + 1) begin
            @(negedge clk); @(posedge clk);
        end
        #2;
        rstn = 1'b0;
        #1;
        check_fsm("T6_async_mid_dec", ST_IDLE, 1'b0, 1'b0, 1'b0, 3'd0, 2'b00);
        if (dut.in_shift_reg === 16'h0000) pass_cnt = pass_cnt + 1;
        else begin fail_cnt = fail_cnt + 1; $display("FAIL [T6_shift_reset]"); end

        @(posedge clk);
        @(negedge clk);
        rstn = 1'b1; viterbi_enable = 1'b1; input_data = frame_ef52;
        @(posedge clk);
        @(negedge clk);
        viterbi_enable = 1'b0; input_data = frame_ef52;
        #4;
        check_fsm("T6_recover_load", ST_LOAD, 1'b0, 1'b1, 1'b0, 3'd0, 2'b00);
        @(posedge clk);

        $display("SUMMARY fsm_controller: PASS=%0d TOTAL FAIL: %0d", pass_cnt, fail_cnt);
        if (fail_cnt == 0) begin
            $display("ALL TESTS PASSED");
        end else begin
            $display("TESTS FAILED");
        end
        $finish;
    end

endmodule
