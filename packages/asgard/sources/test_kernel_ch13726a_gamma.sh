#!/bin/bash
# spec: SCR-2 KERN-1
# requires: cmd:cc file:packages/linux/src/drivers/gpu/drm/panel/panel-ch13726a-gamma.h
# The bottom panel's 120 Hz gamma code (panel-ch13726a-gamma.h), compiled on the host: its packing must give the
# bytes DarkLucario's scripts send to the panel (Ayn-Thor-Bottom-Screen-120Hz-Fix, MIT: restore_60hz.sh's stock
# curve, apply_120hz_fix.sh's 120 Hz one), unpacking must invert it, the untuned scale applied to their stock curve
# must give their 120 Hz curve exactly, and tuning must stay a valid curve: never falling, never past 1023.
set -eu
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
DIR=$(mktemp -d)
trap 'rm -rf "$DIR"' EXIT
cat > "$DIR/t.c" <<'EOF'
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "panel-ch13726a-gamma.h"

static int fails;
#define CHECK(c, ...) do { if (!(c)) { fails++; printf("FAIL: " __VA_ARGS__); printf("\n"); } } while (0)

/* Stock (60 Hz) and 120 Hz curves, R G B, as DarkLucario's scripts send them. */
static const unsigned short stock[3][34] = {
	{0,134,166,207,229,266,296,320,356,383,408,431,469,503,531,559,572,585,612,637,661,674,686,698,712,727,739,751,765,770,773,777,780,783},
	{0,208,230,231,254,274,295,315,346,372,395,416,453,486,512,537,550,562,586,609,632,643,654,665,676,687,698,709,720,726,729,732,735,736},
	{0,226,240,255,279,309,336,359,394,423,446,469,505,538,566,592,605,617,643,665,689,700,711,723,735,746,758,770,781,787,790,793,796,798},
};
static const unsigned short fix120[3][34] = {
	{0,28,36,48,58,75,94,114,143,171,201,231,270,308,340,370,386,398,417,436,456,470,485,500,519,538,556,573,592,602,611,618,623,626},
	{0,44,50,53,64,77,93,112,137,164,192,220,258,294,324,351,367,378,395,412,432,444,458,473,489,506,522,539,556,567,575,582,587,589},
	{0,71,76,83,97,115,135,157,187,217,247,277,316,353,386,415,431,442,461,478,498,510,522,536,551,565,581,596,610,620,626,632,636,638},
};
/* The B2/B3/B4 payloads of restore_60hz.sh (stock red) and apply_120hz_fix.sh (120 Hz red) */
static const unsigned char stock_red[43] = {
	0x00,0x00,0x86,0xa6,0xcf,0x54,0xe5,0x0a,0x28,0x40,0x55,0x64,0x7f,0x98,0xaf,
	0xa5,0xd5,0xf7,0x13,0x2f,0xaa,0x3c,0x49,0x64,0x7d,0xaa,0x95,0xa2,0xae,0xba,
	0xaa,0xc8,0xd7,0xe3,0xef,0xfe,0xfd,0x02,0x05,0x09,0x0f,0x0c,0x0f,
};
static const unsigned char fix_blue[43] = {
	0x00,0x00,0x47,0x4c,0x53,0x00,0x61,0x73,0x87,0x9d,0x40,0xbb,0xd9,0xf7,0x15,
	0x55,0x3c,0x61,0x82,0x9f,0x55,0xaf,0xba,0xcd,0xde,0xa5,0xf2,0xfe,0x0a,0x18,
	0xaa,0x27,0x35,0x45,0x54,0xaa,0x62,0x6c,0x72,0x78,0x0a,0x7c,0x7e,
};
/* The driver's default tuning: gamma120[] in panel-ddic-ch13726a.c */
static const int untuned[3] = { 1000, 1000, 1000 };

static void pack_all(const unsigned short *taps, unsigned char *out)
{
	int r, first = 0, n = 0;

	for (r = 0; r < 3; r++) {
		int len = ch13726a_gamma_pack(&taps[first], ch13726a_gamma_reg_taps[r], &out[n]);

		CHECK(len == ch13726a_gamma_reg_len[r], "register %d packed to %d bytes", r, len);
		CHECK(len == ch13726a_gamma_packed_len(ch13726a_gamma_reg_taps[r]), "packed_len of register %d", r);
		first += ch13726a_gamma_reg_taps[r];
		n += len;
	}
}

int main(void)
{
	unsigned char bytes[43];
	unsigned short back[34], out[34];
	int c, i, r, n, worst = 0;

	pack_all(stock[0], bytes);
	CHECK(!memcmp(bytes, stock_red, 43), "stock red doesn't pack to restore_60hz.sh's B2-B4");
	pack_all(fix120[2], bytes);
	CHECK(!memcmp(bytes, fix_blue, 43), "120 Hz blue doesn't pack to apply_120hz_fix.sh's B8-BA");

	for (c = 0; c < 3; c++) {
		pack_all(stock[c], bytes);
		for (r = 0, n = 0, i = 0; r < 3; i += ch13726a_gamma_reg_len[r], r++)
			n += ch13726a_gamma_unpack(&bytes[i], ch13726a_gamma_reg_len[r], &back[n]);
		CHECK(n == 34 && !memcmp(back, stock[c], sizeof(back)), "colour %d doesn't unpack back", c);
		CHECK(ch13726a_gamma_valid(stock[c]), "stock colour %d not valid", c);

		ch13726a_gamma_scale(stock[c], c, untuned, 1000, NULL, out);
		CHECK(ch13726a_gamma_valid(out), "scaled colour %d not valid", c);
		for (i = 1; i < 34; i++) {
			int d = abs((int)out[i] - (int)fix120[c][i]);
			if (d > worst)
				worst = d;
		}

		/* master scales everything */
		ch13726a_gamma_scale(stock[c], c, untuned, 500, NULL, back);
		CHECK(abs((int)back[33] - ((int)fix120[c][33] + 1) / 2) <= 1, "colour %d master 500", c);
		{
			/* a factor moves its anchor tap exactly and leaves the others' anchors alone */
			const int lift[3] = { 1000, 1000, 1100 };
			ch13726a_gamma_scale(stock[c], c, lift, 1000, NULL, back);
			CHECK(abs((int)back[33] - (int)(fix120[c][33] * 11 + 5) / 10) <= 1, "colour %d white +10%%", c);
			CHECK(back[17] == out[17] && back[1] == out[1], "colour %d white factor moved taps 1/17", c);
			CHECK(back[25] > out[25], "colour %d white factor didn't reach tap 25", c);
		}
		{
			/* a big factor clamps at 1023, a reversed tuning still never falls */
			const int big[3] = { 3000, 3000, 3000 }, fall[3] = { 3000, 1000, 200 };
			ch13726a_gamma_scale(stock[c], c, big, 1000, NULL, back);
			CHECK(ch13726a_gamma_valid(back) && back[33] == 1023, "colour %d clamp", c);
			ch13726a_gamma_scale(stock[c], c, fall, 1000, NULL, back);
			CHECK(ch13726a_gamma_valid(back), "colour %d falling tuning", c);
		}
		{
			/* per-tap factors (gamma120_taps): all 1000 is the untuned curve; one factor moves only its tap;
			 * out-of-range factors clamp and the curve stays valid */
			int taps[34], k;

			for (k = 0; k < 34; k++)
				taps[k] = 1000;
			ch13726a_gamma_scale(stock[c], c, untuned, 1000, taps, back);
			CHECK(!memcmp(back, out, sizeof(back)), "colour %d per-tap 1000 changed the curve", c);
			taps[10] = 1100;
			ch13726a_gamma_scale(stock[c], c, untuned, 1000, taps, back);
			CHECK(abs((int)back[10] - (int)(fix120[c][10] * 11 + 5) / 10) <= 1, "colour %d tap 10 +10%%", c);
			for (k = 0; k < 34; k++)
				if (k != 10 && back[k] != out[k] && !(k > 10 && back[k] == back[10]))
					CHECK(0, "colour %d tap 10's factor moved tap %d", c, k);
			for (k = 0; k < 34; k++)
				taps[k] = k % 2 ? 100000 : -5;
			ch13726a_gamma_scale(stock[c], c, untuned, 1000, taps, back);
			CHECK(ch13726a_gamma_valid(back) && back[33] == 1023, "colour %d wild per-tap factors", c);
		}
	}
	CHECK(worst == 0, "the untuned curve is %d steps from DarkLucario's 120 Hz curve", worst);

	{
		unsigned short bad[34];
		memcpy(bad, stock[0], sizeof(bad));
		bad[10] = 5;
		CHECK(!ch13726a_gamma_valid(bad), "a falling curve passed");
		memset(bad, 0xff, sizeof(bad));
		CHECK(!ch13726a_gamma_valid(bad), "an all-0xff readback passed");
		memset(bad, 0, sizeof(bad));
		CHECK(!ch13726a_gamma_valid(bad), "an all-zero readback passed");
	}
	printf("worst step from DarkLucario's curve: %d\n", worst);
	return fails ? 1 : 0;
}
EOF
cc -Wall -Werror -I"$ROOT/packages/linux/src/drivers/gpu/drm/panel" -o "$DIR/t" "$DIR/t.c"
"$DIR/t"
echo ok
