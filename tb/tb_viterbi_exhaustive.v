module tb_viterbi_exhaustive;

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

    initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
    end

    // Reference Viterbi decoder using 5-bit unsigned arithmetic with INIT = 16
    function [7:0] ref_viterbi_5bit_init16;
        input [15:0] cw;
        integer      step;
        reg   [1:0]  rx;
        reg   [1:0]  bm0, bm1, bm2, bm3;
        reg   [4:0]  p0, p1, p2, p3;
        reg   [4:0]  np0, np1, np2, np3;
        reg   [4:0]  sa0, sb0, sa1, sb1, sa2, sb2, sa3, sb3;
        reg   [7:0]  h0, h1, h2, h3;
        reg   [7:0]  nh0, nh1, nh2, nh3;
        reg   [4:0]  m01, m23;
        reg   [7:0]  hm01, hm23;
        begin
            p0 = 5'd0;  p1 = 5'd16; p2 = 5'd16; p3 = 5'd16;
            h0 = 8'd0;  h1 = 8'd0;  h2 = 8'd0;  h3 = 8'd0;
            for (step = 0; step < 8; step = step + 1) begin
                rx  = cw[15 - 2*step -: 2];
                bm0 = {1'b0, rx[1]} + {1'b0, rx[0]};
                bm1 = {1'b0, rx[1]} + {1'b0, ~rx[0]};
                bm2 = {1'b0, ~rx[1]} + {1'b0, rx[0]};
                bm3 = {1'b0, ~rx[1]} + {1'b0, ~rx[0]};

                sa0 = p0 + {3'b000, bm0}; sb0 = p1 + {3'b000, bm3};
                sa1 = p2 + {3'b000, bm2}; sb1 = p3 + {3'b000, bm1};
                sa2 = p0 + {3'b000, bm3}; sb2 = p1 + {3'b000, bm0};
                sa3 = p2 + {3'b000, bm1}; sb3 = p3 + {3'b000, bm2};

                if (sa0 > sb0) begin np0 = sb0; nh0 = {h1[6:0], 1'b0}; end
                else           begin np0 = sa0; nh0 = {h0[6:0], 1'b0}; end
                if (sa1 > sb1) begin np1 = sb1; nh1 = {h3[6:0], 1'b0}; end
                else           begin np1 = sa1; nh1 = {h2[6:0], 1'b0}; end
                if (sa2 > sb2) begin np2 = sb2; nh2 = {h1[6:0], 1'b1}; end
                else           begin np2 = sa2; nh2 = {h0[6:0], 1'b1}; end
                if (sa3 > sb3) begin np3 = sb3; nh3 = {h3[6:0], 1'b1}; end
                else           begin np3 = sa3; nh3 = {h2[6:0], 1'b1}; end

                p0 = np0; p1 = np1; p2 = np2; p3 = np3;
                h0 = nh0; h1 = nh1; h2 = nh2; h3 = nh3;
            end

            if (p0 <= p1) begin m01 = p0; hm01 = h0; end
            else          begin m01 = p1; hm01 = h1; end
            if (p2 <= p3) begin m23 = p2; hm23 = h2; end
            else          begin m23 = p3; hm23 = h3; end
            if (m01 <= m23) ref_viterbi_5bit_init16 = hm01;
            else            ref_viterbi_5bit_init16 = hm23;
        end
    endfunction

    integer cw_idx;
    integer s;
    integer pass_cnt;
    integer fail_cnt;
    integer overflow_cnt;
    integer max_pm   [0:8];
    integer max_cand [0:8];

    reg [15:0] cur_cw;
    reg [7:0]  exp_msg;
    reg [3:0]  c_a0, c_b0, c_a1, c_b1, c_a2, c_b2, c_a3, c_b3;
    integer    step_pm_max;
    integer    step_cand_max;

    task update_pm_stats;
        input integer idx;
        integer v;
        begin
            step_pm_max = {29'd0, dut.u_acsu.pm_s00};
            v = {29'd0, dut.u_acsu.pm_s01}; if (v > step_pm_max) step_pm_max = v;
            v = {29'd0, dut.u_acsu.pm_s10}; if (v > step_pm_max) step_pm_max = v;
            v = {29'd0, dut.u_acsu.pm_s11}; if (v > step_pm_max) step_pm_max = v;
            if (step_pm_max > max_pm[idx]) max_pm[idx] = step_pm_max;
        end
    endtask

    task update_cand_stats;
        input integer idx;
        integer v;
        begin
            // 4-bit untruncated candidate sums matching rtl/acsu.v equations
            c_a0 = {1'b0, dut.u_acsu.pm_s00} + {2'b00, dut.u_bmu.bm_00};
            c_b0 = {1'b0, dut.u_acsu.pm_s01} + {2'b00, dut.u_bmu.bm_11};
            c_a1 = {1'b0, dut.u_acsu.pm_s10} + {2'b00, dut.u_bmu.bm_10};
            c_b1 = {1'b0, dut.u_acsu.pm_s11} + {2'b00, dut.u_bmu.bm_01};
            c_a2 = {1'b0, dut.u_acsu.pm_s00} + {2'b00, dut.u_bmu.bm_11};
            c_b2 = {1'b0, dut.u_acsu.pm_s01} + {2'b00, dut.u_bmu.bm_00};
            c_a3 = {1'b0, dut.u_acsu.pm_s10} + {2'b00, dut.u_bmu.bm_01};
            c_b3 = {1'b0, dut.u_acsu.pm_s11} + {2'b00, dut.u_bmu.bm_10};

            step_cand_max = {28'd0, c_a0};
            v = {28'd0, c_b0}; if (v > step_cand_max) step_cand_max = v;
            v = {28'd0, c_a1}; if (v > step_cand_max) step_cand_max = v;
            v = {28'd0, c_b1}; if (v > step_cand_max) step_cand_max = v;
            v = {28'd0, c_a2}; if (v > step_cand_max) step_cand_max = v;
            v = {28'd0, c_b2}; if (v > step_cand_max) step_cand_max = v;
            v = {28'd0, c_a3}; if (v > step_cand_max) step_cand_max = v;
            v = {28'd0, c_b3}; if (v > step_cand_max) step_cand_max = v;

            if (step_cand_max > 7) overflow_cnt = overflow_cnt + 1;
            if (step_cand_max > max_cand[idx]) max_cand[idx] = step_cand_max;
        end
    endtask

    initial begin
        pass_cnt     = 0;
        fail_cnt     = 0;
        overflow_cnt = 0;
        for (s = 0; s <= 8; s = s + 1) begin
            max_pm[s]   = 0;
            max_cand[s] = 0;
        end

        rstn           = 1'b0;
        viterbi_enable = 1'b0;
        input_data     = 16'h0000;
        @(posedge clk);
        @(negedge clk);
        rstn = 1'b1;
        @(posedge clk);

        for (cw_idx = 0; cw_idx < 65536; cw_idx = cw_idx + 1) begin
            cur_cw  = cw_idx[15:0];
            exp_msg = ref_viterbi_5bit_init16(cur_cw);

            // C1: ST_IDLE -> ST_LOAD (launch)
            @(negedge clk);
            viterbi_enable = 1'b1;
            input_data     = cur_cw;
            @(posedge clk);

            // C2: ST_LOAD (latch input_data, assert init)
            @(negedge clk);
            viterbi_enable = 1'b0;
            input_data     = cur_cw;
            @(posedge clk);
            #1;
            // After init edge: t0 PM = [0, 4, 4, 4]
            update_pm_stats(0);

            // C3..C10: 8 ST_DECODE cycles (t1..t8)
            for (s = 1; s <= 8; s = s + 1) begin
                @(negedge clk);
                input_data = 16'h0000;
                #1;
                update_cand_stats(s);
                @(posedge clk);
                #1;
                update_pm_stats(s);
            end

            // C11: ST_DONE (check output_done and output_data)
            @(negedge clk);
            if (output_done === 1'b1 && output_data === exp_msg) begin
                pass_cnt = pass_cnt + 1;
            end else begin
                fail_cnt = fail_cnt + 1;
                if (fail_cnt <= 10) begin
                    $display("FAIL cw=0x%04X done=%0b got=0x%02X exp=0x%02X",
                             cur_cw, output_done, output_data, exp_msg);
                end
            end
            @(posedge clk);
        end

        $display("=== EXHAUSTIVE 65536 RTL VERIFICATION (3-bit INIT=4 vs 5-bit INIT=16) ===");
        $display("TOTAL_FRAMES=%0d PASS=%0d FAIL=%0d OVERFLOW=%0d",
                 pass_cnt + fail_cnt, pass_cnt, fail_cnt, overflow_cnt);
        $display("MAX_PM_BY_STEP (t0..t8):   [%0d, %0d, %0d, %0d, %0d, %0d, %0d, %0d, %0d]",
                 max_pm[0], max_pm[1], max_pm[2], max_pm[3], max_pm[4],
                 max_pm[5], max_pm[6], max_pm[7], max_pm[8]);
        $display("MAX_CAND_BY_STEP (t0..t8): [%0d, %0d, %0d, %0d, %0d, %0d, %0d, %0d, %0d]",
                 max_cand[0], max_cand[1], max_cand[2], max_cand[3], max_cand[4],
                 max_cand[5], max_cand[6], max_cand[7], max_cand[8]);
        if (fail_cnt == 0 && overflow_cnt == 0 && pass_cnt == 65536) begin
            $display("EXHAUSTIVE ALL PASSED");
        end else begin
            $display("EXHAUSTIVE FAILED");
        end
        $finish;
    end

endmodule
