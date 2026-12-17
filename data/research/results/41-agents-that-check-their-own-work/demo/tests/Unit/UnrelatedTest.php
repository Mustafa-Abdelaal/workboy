<?php

declare(strict_types=1);

namespace Tests\Unit;

use PHPUnit\Framework\TestCase;

final class UnrelatedTest extends TestCase
{
    public function test_nothing(): void
    {
        $this->assertTrue(true);
    }
}
