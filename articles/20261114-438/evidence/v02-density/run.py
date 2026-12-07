"""
DNA as a storage medium -- information density arithmetic.

Facts used:
  * 4 bases (A,T,G,C) => log2(4) = 2 bits per base pair in the ideal channel.
  * human haploid genome ~3.1e9 bp (GRCh38: 3,099,734,149 bp).
  * diploid ~6.2e9 bp.
We compare to consumer storage and to the physical mass of DNA.
"""
import math

HAPLOID_BP = 3_099_734_149
BITS_PER_BP = 2
DIPLOID_BP = 2 * HAPLOID_BP


def fmt_bytes(b):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if b < 1024:
            return "%.2f %s" % (b, unit)
        b /= 1024
    return "%.2f PB" % b


def main():
    print("=" * 64)
    print("DNA INFORMATION DENSITY")
    print("=" * 64)
    raw_haploid_bits = HAPLOID_BP * BITS_PER_BP
    raw_diploid_bits = DIPLOID_BP * BITS_PER_BP
    print("haploid  : %d bp -> %d bits -> %s" % (HAPLOID_BP, raw_haploid_bits, fmt_bytes(raw_haploid_bits / 8)))
    print("diploid  : %d bp -> %d bits -> %s" % (DIPLOID_BP, raw_diploid_bits, fmt_bytes(raw_diploid_bits / 8)))

    # A naive "one byte per base" encoding, which is what a first draft of a
    # genome file (FASTQ without compression) actually looks like.
    naive = DIPLOID_BP
    print("diploid, naive 1 byte/base (FASTQ text-ish): %s" % fmt_bytes(naive))

    # Mass of one human diploid genome (approx 3.3 pg per diploid cell).
    pg = 6.6
    grams_per_genome = pg * 1e-12
    bits_per_gram = raw_diploid_bits / grams_per_genome
    print("\nphysical: ~%.1f pg DNA per diploid cell" % pg)
    print("theoretical density: %.3e bits/g = %.1f EB/g" % (bits_per_gram, bits_per_gram / 8 / 1e18))

    # How many copies fit in 1 gram, and total raw bits.
    copies = 1e12 / pg
    print("copies of diploid genome in 1 g: %.3e" % copies)

    # Reality check: synthesis, not sequencing.
    # Carlson curve: synthesized DNA ~ $0.00002-0.0001 per base in 2024 (order of magnitude).
    for price_per_bp in (1e-4, 2e-5):
        cost = HAPLOID_BP * price_per_bp
        print("\nsynthesizing one haploid genome copy at $%.0e/bp = $%.0f" % (price_per_bp, cost))
        print("  bytes per dollar: %.1f" % ((raw_diploid_bits / 8) / cost))


if __name__ == "__main__":
    main()
