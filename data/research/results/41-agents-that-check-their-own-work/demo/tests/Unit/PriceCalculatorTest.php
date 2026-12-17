<?php

declare(strict_types=1);

namespace Tests\Unit;

use App\Services\PriceCalculator;
use PHPUnit\Framework\TestCase;

final class PriceCalculatorTest extends TestCase
{
    public function test_with_vat(): void
    {
        $this->assertSame(114.0, (new PriceCalculator())->withVat(100.0));
    }

    public function test_total(): void
    {
        $this->assertSame(3.5, (new PriceCalculator())->total([1.25, 2.25]));
    }
}
