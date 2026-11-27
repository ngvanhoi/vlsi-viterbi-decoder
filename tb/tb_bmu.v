module tb_bmu;

    reg  [1:0] rx_pair;
    wire [1:0] bm_00;
    wire [1:0] bm_01;
    wire [1:0] bm_10;
    wire [1:0] bm_11;

    bmu dut (
        .rx_pair (rx_pair),
        .bm_00   (bm_00),
        .bm_01   (bm_01),
        .bm_10   (bm_10),
        .bm_11   (bm_11)
    );

    integer pass_cnt;
    integer fail_cnt;

    task check_bmu;
        input [1:0] in_rx;
        input [1:0] exp_00;
        input [1:0] exp_01;
        input [1:0] exp_10;
        input [1:0] exp_11;
        reg         exp_s;
        begin
            rx_pair = in_rx;
            #1;
            exp_s = in_rx[1] ^ in_rx[0];
            if (bm_00 === exp_00 && bm_01 === exp_01 &&
                bm_10 === exp_10 && bm_11 === exp_11 &&
                dut.s === exp_s) begin
                pass_cnt = pass_cnt + 1;
                $display("PASS rx_pair=%02b -> bm=[%0d,%0d,%0d,%0d] s=%0b",
                         rx_pair, bm_00, bm_01, bm_10, bm_11, dut.s);
            end else begin
                fail_cnt = fail_cnt + 1;
                $display("FAIL rx_pair=%02b -> got=[%0d,%0d,%0d,%0d] exp=[%0d,%0d,%0d,%0d]",
                         rx_pair, bm_00, bm_01, bm_10, bm_11, exp_00, exp_01, exp_10, exp_11);
            end
        end
    endtask

    initial begin
        pass_cnt = 0;
        fail_cnt = 0;
        rx_pair  = 2'b00;

        $display("=== UNIT TB: bmu ===");
        check_bmu(2'b00, 2'd0, 2'd1, 2'd1, 2'd2);
        check_bmu(2'b01, 2'd1, 2'd0, 2'd2, 2'd1);
        check_bmu(2'b10, 2'd1, 2'd2, 2'd0, 2'd1);
        check_bmu(2'b11, 2'd2, 2'd1, 2'd1, 2'd0);

        $display("SUMMARY bmu: PASS=%0d TOTAL FAIL: %0d", pass_cnt, fail_cnt);
        if (fail_cnt == 0) begin
            $display("ALL TESTS PASSED");
        end else begin
            $display("TESTS FAILED");
        end
        $finish;
    end

endmodule
