<?php

declare(strict_types=1);

namespace App\Models;

use App\Services\PriceCalculator;

final class Invoice
{
    /** @param list<float> $lines */
    public function __construct(private array $lines) {}

    public function grandTotal(): float
    {
        $calc = new PriceCalculator();
        return $calc->withVat($calc->total($this->lines));
    }
}
