<?php
/**
 * Tests for commonhold-level-1/usp.php, without WordPress: php test-level-1.php
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level1
 */

namespace Commonhold\Level1;

error_reporting( E_ALL );
set_error_handler(
	static function ( int $level, string $message, string $file, int $line ): bool {
		throw new \ErrorException( $message, 0, $level, $file, $line );
	}
);
require __DIR__ . '/commonhold-level-1/usp.php';

$failed = 0;
$same   = static function ( $expected, $actual, string $name ) use ( &$failed ): void {
	if ( $expected !== $actual ) {
		++$failed;
		echo "FAIL $name\n  expected " . json_encode( $expected ) . "\n  found    " . json_encode( $actual ) . "\n";
	}
};
$code   = static function ( callable $run ): string {
	try {
		$run();
	} catch ( Problem $problem ) {
		return strtok( $problem->getMessage(), ':' );
	}
	return 'none';
};

$never = array( 'allowed' => false, 'until' => '' );
$cut   = array(
	'id'           => 'service-1',
	'name'         => 'Haircut',
	'description'  => '',
	'minutes'      => 45,
	'price'        => '32.5000',
	'price_min'    => '0',
	'price_max'    => '0',
	'deposit'      => null,
	'payment'      => 'at_service',
	'approval'     => false,
	'cancellation' => array( 'allowed' => true, 'until' => 'PT24H' ),
	'rescheduling' => $never,
	'visits'       => false,
);
$usp   = static function ( array $change = array() ) use ( $cut ): array {
	return service( $change + $cut, 'salon.example', 'EUR' );
};

// A service has every field that USP requires.
$same( array(), array_diff( array( 'id', 'business_id', 'name', 'type', 'duration', 'pricing', 'channel', 'policies' ), array_keys( $usp() ) ), 'required fields' );
$same( array( 'model' => 'fixed', 'amount' => 3250, 'currency' => 'EUR' ), $usp()['pricing'], 'price' );
$same( array( 'allowed' => true, 'no_cancellation_after' => 'PT24H' ), $usp()['policies']['cancellation'], 'cancelling' );
$same( array( 'allowed' => false ), $usp()['policies']['rescheduling'], 'rescheduling' );
$same( 'manual', $usp( array( 'approval' => true ) )['policies']['confirmation_mode'], 'approval' );

$same( 'at_business_location', $usp()['channel']['type'], 'place' );
$same( 'at_buyer_location', $usp( array( 'visits' => true ) )['channel']['type'], 'place of the customer' );

// Without a price nothing is called free.
$same( array( 'model' => 'variable', 'currency' => 'EUR' ), $usp( array( 'price' => '0' ) )['pricing'], 'no price' );
$same( array( 'min' => 4500, 'max' => 8000 ), $usp( array( 'price' => null, 'price_min' => '45', 'price_max' => '80' ) )['pricing']['price_range'], 'range of prices' );
$same( 32, minor( '32', 'ISK' ), 'a currency without a smaller unit' );
$same( 1999, minor( 19.99, 'EUR' ), 'rounding' );

// A deposit is only required if there is one.
$paid = $usp( array( 'payment' => 'deposit_required', 'deposit' => '10' ) );
$same( array( 'type' => 'fixed', 'value' => 1000 ), $paid['pricing']['deposit'], 'deposit' );
$same( 'deposit_required', $paid['policies']['payment_timing'], 'deposit is required' );
$same( 'at_booking', $usp( array( 'payment' => 'deposit_required' ) )['policies']['payment_timing'], 'no deposit' );

// Days are read in the time zone that was asked for; the last one is included.
$berlin = new \DateTimeZone( 'Europe/Berlin' );
$week   = array( 'start_date' => '2027-01-04', 'end_date' => '2027-01-10' );
list( $from, $to ) = range( $week, $berlin );
$same( '2027-01-04T00:00:00+01:00 2027-01-11T00:00:00+01:00', $from->format( 'c' ) . ' ' . $to->format( 'c' ), 'range' );
$same( 7, count( days( $from, $to, $berlin ) ), 'seven days' );
list( $from, $to ) = range( array( 'start_date' => '2027-01-06', 'end_date' => '2027-01-06', 'date_bounds_timezone' => 'Pacific/Auckland' ), $berlin );
$same( array( '2027-01-05', '2027-01-06' ), days( $from, $to, $berlin ), 'a day in Auckland touches two in Berlin' );
$same( 'none', $code( static function () use ( $berlin ) { range( array( 'start_date' => '2027-03-22', 'end_date' => '2027-03-28' ), $berlin ); } ), 'a week with a change of the clock' );
$same( 'none', $code( static function () use ( $berlin ) { range( array( 'start_date' => '2027-01-05T10:00:00Z', 'end_date' => '2027-01-05T12:00:00+01:30' ), $berlin ); } ), 'times' );
foreach (
	array(
		'range_too_wide'   => array( array( 'end_date' => '2027-01-11' ), array( 'end_date' => '9999-12-31' ) ),
		'validation_error' => array(
			array( 'end_date' => '2027-01-03' ),
			array( 'start_date' => '2027-02-30' ),
			array( 'start_date' => 'tomorrow' ),
			array( 'start_date' => '2027-01-04T10:00:00' ),
			array( 'start_date' => "2027-01-04\n" ),
			array( 'start_date' => array() ),
			array( 'date_bounds_timezone' => 'Mars' ),
			array( 'date_bounds_timezone' => '+01:00' ),
		),
	) as $expected => $changes
) {
	foreach ( $changes as $change ) {
		$same( $expected, $code( static function () use ( $change, $week, $berlin ) { range( $change + $week, $berlin ); } ), 'range ' . json_encode( $change ) );
	}
}

// A free time carries the offset of its own day.
$free = static function ( string $day, int $minute, string $staff = 'staff-1', array $location = array() ): array {
	return compact( 'day', 'minute', 'staff', 'location' );
};
$slot = slot( $cut, $free( '2027-01-05', 630 ), $berlin );
$same( array( '2027-01-05T10:30:00+01:00', '2027-01-05T11:15:00+01:00', 'PT45M' ), array( $slot['start'], $slot['end'], $slot['duration'] ), 'winter' );
$same( '2027-07-06T10:30:00+02:00', slot( $cut, $free( '2027-07-06', 630 ), $berlin )['start'], 'summer' );
$same( null, slot( $cut, $free( '2027-03-28', 150 ), $berlin ), 'half past two does not exist on this day' );
$same( '2027-03-28T03:15:00+02:00', slot( $cut, $free( '2027-03-28', 90 ), $berlin )['end'], 'across the change of the clock' );
$same( null, slot( $cut, $free( '2027-01-05', 1440 ), $berlin ), 'after midnight' );
$same( array( array( 'id' => 'staff-1', 'type' => 'staff' ) ), $slot['resources'], 'staff without a name' );

// Only free times in the range and in the future, in order and in pages.
$now    = new \DateTimeImmutable( '2027-01-05T10:00:00+01:00' );
$source = static function ( array $service, string $day ) use ( $free ): array {
	$times = array();
	foreach ( array( 'staff-10', 'staff-2' ) as $staff ) {
		for ( $minute = 1020; $minute >= 540; $minute -= 15 ) {
			$times[] = $free( $day, $minute, $staff );
		}
	}
	return $times;
};
$ask    = static function ( array $input ) use ( $week, $cut, $source, $berlin, $now ): array {
	return availability( $input + $week, $cut, $source, $berlin, $now );
};
$first  = $ask( array() );
$same( '2027-01-05T10:15:00+01:00 staff-2', $first['slots'][0]['start'] . ' ' . $first['slots'][0]['resources'][0]['id'], 'the first free time' );
$same( array( PAGE_SIZE, true ), array( count( $first['slots'] ), $first['pagination']['has_more'] ), 'the first page' );
$all    = $first['slots'];
$cursor = $first['pagination']['cursor'];
while ( $cursor ) {
	$page   = $ask( array( 'cursor' => $cursor ) );
	$all    = array_merge( $all, $page['slots'] );
	$cursor = $page['pagination']['cursor'];
}
$same( 2 * ( 28 + 5 * 33 ), count( $all ), 'all pages' );
$same( count( $all ), count( array_unique( array_column( $all, 'id' ) ) ), 'no free time twice' );
$starts = array_map( 'strtotime', array_column( $all, 'start' ) );
$sorted = $starts;
sort( $sorted );
$same( $sorted, $starts, 'in order' );
$same( array( 'staff-10' ), array_values( array_unique( array_column( array_merge( ...array_column( $ask( array( 'resource_id' => 'staff-10' ) )['slots'], 'resources' ) ), 'id' ) ) ), 'one person' );
$same( array(), $ask( array( 'start_date' => '2026-12-01', 'end_date' => '2026-12-02' ) )['slots'], 'the past' );
$same( 'validation_error', $code( static function () use ( $ask ) { $ask( array( 'cursor' => '0 or 1' ) ); } ), 'a cursor of its own' );
$short = $ask( array( 'start_date' => '2027-01-05T11:00:00+01:00', 'end_date' => '2027-01-05T12:00:00+01:00', 'resource_id' => 'staff-2' ) );
$same( array( '11:00', '11:15', '11:30', '11:45' ), array_map( static function ( array $slot ): string { return substr( $slot['start'], 11, 5 ); }, $short['slots'] ), 'an hour' );

// Looking up names what was not found.
$found = lookup( array( 'service-1', 'x', 'service-1', array() ), array( $usp() ) );
$same( 1, count( $found['services'] ), 'found once' );
$same( array( '$.ids[1]', '$.ids[3]' ), array_values( array_filter( array_map( static function ( array $message ) { return $message['path'] ?? null; }, $found['messages'] ) ) ), 'not found' );

// The way to the endpoint.
$card = card( str_repeat( 'ü', 200 ), 'https://www.salon.example/', 'https://www.salon.example/mcp', '0.1.0' );
$same( 'example.salon/appointments', $card['name'], 'name of the card' );
$same( 100, preg_match_all( '/./us', $card['description'] ), 'length of the description' );
$same( 'urn:air:salon.example:appointments', entry( 'Salon', 'https://www.salon.example/', '', 0, array() )['identifier'], 'entry' );

// Nothing that can be asked stops the program in another way than with a problem.
mt_srand( 1 );
$odd = array( null, true, 7, -1.5, '', 'x', array(), array( array() ), "\xff", '0000-00-00', '2027-01-05', '9999-12-31', '0001-01-01', '2027-01-05T23:59:59.5Z', 'UTC', 'after-0', 'after-999999' );
for ( $i = 0; $i < 5000; $i++ ) {
	$input = $week;
	foreach ( array( 'start_date', 'end_date', 'date_bounds_timezone', 'cursor', 'resource_id', 'location_id' ) as $key ) {
		if ( 0 === mt_rand( 0, 2 ) ) {
			$input[ $key ] = $odd[ array_rand( $odd ) ];
		}
	}
	$code( static function () use ( $ask, $input ) { $ask( $input ); } );
}

echo $failed ? "$failed failed\n" : "all passed\n";
exit( $failed ? 1 : 0 );
