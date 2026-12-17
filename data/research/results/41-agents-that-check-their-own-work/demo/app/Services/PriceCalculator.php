<?php

declare(strict_types=1);

namespace App\Services;

final class PriceCalculator
{
    /** Adds VAT to a net amount, rounded to 2 places. */
    public function withVat(float $net, float $rate = 0.14): float
    {
        return round($net * (1 + $rate), 2);
    }

    /** @param list<float> $lines */
    public function total(array $lines): float
    {
        return round(array_sum($lines), 2);
    }
}
