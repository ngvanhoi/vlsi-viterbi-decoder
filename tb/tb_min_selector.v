module tb_min_selector;

    reg  [4:0] pm_s00;
    reg  [4:0] pm_s01;
    reg  [4:0] pm_s10;
    reg  [4:0] pm_s11;
    reg  [7:0] hist_s00;
    reg  [7:0] hist_s01;
    reg  [7:0] hist_s10;
    reg  [7:0] hist_s11;
    wire [7:0] output_data;

    min_selector dut (
        .pm_s00      (pm_s00),
        .pm_s01      (pm_s01),
        .pm_s10      (pm_s10),
        .pm_s11      (pm_s11),
        .hist_s00    (hist_s00),
        .hist_s01    (hist_s01),
        .hist_s10    (hist_s10),
        .hist_s11    (hist_s11),
        .output_data (output_data)
    );

    integer pass_cnt;
    integer fail_cnt;

    function [7:0] ref_min_sel;
        input [4:0] p0;
        input [4:0] p1;
        input [4:0] p2;
        input [4:0] p3;
        reg   [4:0] m01;
        reg   [4:0] m23;
        reg   [7:0] h01;
        reg   [7:0] h23;
        begin
            if (p0 <= p1) begin
                m01 = p0; h01 = hist_s00;
            end else begin
                m01 = p1; h01 = hist_s01;
            end
            if (p2 <= p3) begin
                m23 = p2; h23 = hist_s10;
            end else begin
                m23 = p3; h23 = hist_s11;
            end
            ref_min_sel = (m01 <= m23) ? h01 : h23;
        end
    endfunction

    task check_sel;
        input [8*20-1:0] label;
        input [4:0]      p0;
        input [4:0]      p1;
        input [4:0]      p2;
        input [4:0]      p3;
        input [7:0]      exp_data;
        begin
            pm_s00 = p0;
            pm_s01 = p1;
            pm_s10 = p2;
            pm_s11 = p3;
            #1;
            if (output_data === exp_data) begin
                pass_cnt = pass_cnt + 1;
            end else begin
                fail_cnt = fail_cnt + 1;
                $display("FAIL [%0s] pm=[%0d,%0d,%0d,%0d] got=0x%02X exp=0x%02X",
                         label, p0, p1, p2, p3, output_data, exp_data);
            end
        end
    endtask

    reg [4:0] vals [0:3];
    integer i0, i1, i2, i3;

    initial begin
        pass_cnt = 0;
        fail_cnt = 0;

        hist_s00 = 8'hA0;
        hist_s01 = 8'hB1;
        hist_s10 = 8'hC2;
        hist_s11 = 8'hD3;

        $display("=== UNIT TB: min_selector ===");

        // T1: Unique minimum for each state
        check_sel("T1_win_S00", 5'd1, 5'd5, 5'd7, 5'd9, 8'hA0);
        check_sel("T1_win_S01", 5'd5, 5'd1, 5'd7, 5'd9, 8'hB1);
        check_sel("T1_win_S10", 5'd5, 5'd7, 5'd1, 5'd9, 8'hC2);
        check_sel("T1_win_S11", 5'd5, 5'd7, 5'd9, 5'd1, 8'hD3);

        // T2: All tie-breaking combinations (S00 > S01 > S10 > S11)
        check_sel("T2_4tie_0",   5'd0,  5'd0,  5'd0,  5'd0,  8'hA0);
        check_sel("T2_4tie_31",  5'd31, 5'd31, 5'd31, 5'd31, 8'hA0);
        check_sel("T2_tie_01",   5'd4,  5'd4,  5'd8,  5'd9,  8'hA0);
        check_sel("T2_tie_02",   5'd4,  5'd8,  5'd4,  5'd9,  8'hA0);
        check_sel("T2_tie_03",   5'd4,  5'd8,  5'd9,  5'd4,  8'hA0);
        check_sel("T2_tie_12",   5'd8,  5'd4,  5'd4,  5'd9,  8'hB1);
        check_sel("T2_tie_13",   5'd8,  5'd4,  5'd9,  5'd4,  8'hB1);
        check_sel("T2_tie_23",   5'd8,  5'd9,  5'd4,  5'd4,  8'hC2);
        check_sel("T2_3tie_012", 5'd3,  5'd3,  5'd3,  5'd9,  8'hA0);
        check_sel("T2_3tie_123", 5'd9,  5'd3,  5'd3,  5'd3,  8'hB1);

        // T3: 4^4 = 256 grid sweep over {0, 1, 16, 31}
        vals[0] = 5'd0;
        vals[1] = 5'd1;
        vals[2] = 5'd16;
        vals[3] = 5'd31;
        for (i0 = 0; i0 < 4; i0 = i0 + 1) begin
            for (i1 = 0; i1 < 4; i1 = i1 + 1) begin
                for (i2 = 0; i2 < 4; i2 = i2 + 1) begin
                    for (i3 = 0; i3 < 4; i3 = i3 + 1) begin
                        check_sel("T3_grid_256",
                                  vals[i0], vals[i1], vals[i2], vals[i3],
                                  ref_min_sel(vals[i0], vals[i1], vals[i2], vals[i3]));
                    end
                end
            end
        end

        $display("SUMMARY min_selector: PASS=%0d TOTAL FAIL: %0d", pass_cnt, fail_cnt);
        if (fail_cnt == 0) begin
            $display("ALL TESTS PASSED");
        end else begin
            $display("TESTS FAILED");
        end
        $finish;
    end

endmodule
