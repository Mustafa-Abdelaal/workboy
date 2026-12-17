<?php

declare(strict_types=1);

namespace Tests\Feature;

use App\Models\Invoice;
use App\Services\PriceCalculator;
use PHPUnit\Framework\TestCase;

final class InvoiceTotalsTest extends TestCase
{
    public function test_grand_total_includes_vat(): void
    {
        $this->assertSame(114.0, (new Invoice([60.0, 40.0]))->grandTotal());
        $this->assertInstanceOf(PriceCalculator::class, new PriceCalculator());
    }
}
