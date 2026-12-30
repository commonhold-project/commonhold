<?php
/**
 * Tests for description.php, without WordPress: php test.php [folder]
 *
 * With a folder, the files for the example are written there for check.py.
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level0
 */

namespace Commonhold\Level0;

error_reporting( E_ALL );
set_error_handler(
	static function ( int $level, string $message, string $file, int $line ): bool {
		throw new \ErrorException( $message, 0, $level, $file, $line );
	}
);
require __DIR__ . '/commonhold-level-0/description.php';

const HOME = 'https://salon.example/';

$failed = 0;
$same   = static function ( $expected, $actual, string $name ) use ( &$failed ): void {
	if ( $expected !== $actual ) {
		++$failed;
		echo "FAIL $name\n  expected " . json_encode( $expected ) . "\n  found    " . json_encode( $actual ) . "\n";
	}
};

$day  = array( array( 'opens' => '09:00', 'closes' => '18:00' ), array( 'opens' => '', 'closes' => '' ) );
$form = array(
	'publish'  => '1',
	'kind'     => 'HairSalon',
	'name'     => 'Example Salon',
	'town'     => 'Berlin',
	'country'  => 'de',
	'email'    => 'hello@salon.example',
	'currency' => 'EUR',
	'hours'    => array( 'Tuesday' => $day, 'Wednesday' => $day, 'Thursday' => $day, 'Friday' => $day ),
	'offers'   => array(
		array( 'name' => 'Haircut, short hair', 'price' => '32' ),
		array( 'name' => '', 'price' => '' ),
		array( 'name' => 'Haircut, long hair', 'price' => '45,00' ),
	),
	'queries'  => "hairdresser in Berlin open on Tuesday\r\n\r\nprice of a haircut in Berlin\n",
);

// The example gives the same description as in the example folder.
$problems = array();
$data     = clean( $form, $problems );
$same( array(), $problems, 'no problems' );
$same( $data, clean( $data ), 'cleaning twice changes nothing' );
$same( array(), missing( $data, HOME ), 'nothing missing' );
$example = json_decode( file_get_contents( __DIR__ . '/../example/business.jsonld' ), true );
$example['openingHoursSpecification'] = array( $example['openingHoursSpecification'] );
$found   = description( $data, HOME );
ksort( $example );
ksort( $found );
$same( $example, $found, 'example' );
$catalogue = catalogue( $data, HOME, HOME . 'business.jsonld', gmmktime( 12, 0, 0, 12, 30, 2026 ) );
$same( json_decode( file_get_contents( __DIR__ . '/../example/.well-known/ai-catalog.json' ), true ), $catalogue, 'catalogue' );

// Everything that is needed is reported when it is missing.
$same( array( 'kind', 'name', 'town', 'country', 'contact', 'offers', 'https' ), missing( clean( null ), 'http://salon.example/' ), 'empty form' );
$same( array( 'queries' ), missing( clean( array( 'queries' => 'one' ) + $form ), HOME ), 'one search phrase' );

// What cannot be read is dropped and named.
foreach (
	array(
		'price'     => array( 'offers' => array( array( 'name' => 'Colour', 'price' => 'from 45' ) ) ),
		'offer'     => array( 'offers' => array( array( 'name' => '', 'price' => '45' ) ) ),
		'hours'     => array( 'hours' => array( 'Monday' => array( array( 'opens' => '09:00', 'closes' => '' ) ) ) ),
		'email'     => array( 'email' => 'salon.example' ),
		'telephone' => array( 'telephone' => 'call us' ),
		'country'   => array( 'country' => 'Germany' ),
		'kind'      => array( 'kind' => 'hair salon' ),
	) as $code => $change
) {
	$problems = array();
	clean( $change + $form, $problems );
	$same( array( $code ), $problems, "problem $code" );
}
foreach ( array( '32' => '32.00', '32,5' => '32.50', '32.50' => '32.50', '1.250' => '', '-3' => '', "3\n" => '', '' => '' ) as $typed => $price ) {
	$same( $price, price( (string) $typed ), "price $typed" );
}

// Text stays text.
$same( 'a b & "c"', text( " <b>a</b>\n\0b & \"c\"" ), 'text' );
$same( '', text( array( 'x' ) ), 'an array is no text' );
$same( '', text( "\xff" ), 'broken UTF-8' );
$same( MAX_LENGTH, mb_strlen_or_count( text( str_repeat( 'ü', 500 ) ) ), 'length' );

// Hours of a person belong to the contact, and a break gives two periods.
$break  = array( array( 'opens' => '09:00', 'closes' => '12:00' ), array( 'opens' => '13:00', 'closes' => '17:00' ) );
$person = description( clean( array( 'kind' => 'Person', 'hours' => array( 'Monday' => $break ) ) + $form ), HOME );
$same( false, isset( $person['openingHoursSpecification'] ), 'a person has no opening hours' );
$same( 2, count( $person['contactPoint']['hoursAvailable'] ), 'two periods' );

// There are always two search phrases.
$one = array( 'queries' => '', 'offers' => array( array( 'name' => 'Example Salon', 'price' => '' ) ) );
$same( 2, count( queries( clean( $one + $form ) ) ), 'search phrases' );
$same( 'urn:air:salon.example:business', catalogue( $data, 'https://www.salon.example/', '', 0 )['entries'][0]['identifier'], 'www' );

// Nothing that a form can send stops the program.
mt_srand( 1 );
$odd = array( null, true, 7, -1.5, '', 'x', array(), array( array() ), array( 'a' => 1 ), "\xff", array( array( 'name' => array() ) ) );
for ( $i = 0; $i < 20000; $i++ ) {
	$damaged = $form;
	$key     = array_rand( $damaged );
	if ( is_array( $damaged[ $key ] ) && mt_rand( 0, 1 ) ) {
		$damaged[ $key ][ array_rand( $damaged[ $key ] ) ] = $odd[ array_rand( $odd ) ];
	} else {
		$damaged[ $key ] = $odd[ array_rand( $odd ) ];
	}
	$cleaned = clean( $damaged );
	$same( $cleaned, clean( $cleaned ), 'damaged form' );
	missing( $cleaned, HOME );
	description( $cleaned, HOME );
	catalogue( $cleaned, HOME, HOME, 0 );
}

/**
 * The length in characters; the mbstring extension is not always there.
 *
 * @param string $value Text.
 */
function mb_strlen_or_count( string $value ): int {
	return (int) preg_match_all( '/./us', $value );
}

if ( isset( $argv[1] ) && ! $failed ) {
	mkdir( $argv[1] . '/.well-known', 0777, true );
	copy( __DIR__ . '/../example/index.html', $argv[1] . '/index.html' );
	file_put_contents( $argv[1] . '/business.jsonld', json_encode( description( $data, HOME ) ) );
	file_put_contents( $argv[1] . '/.well-known/ai-catalog.json', json_encode( $catalogue ) );
}
echo $failed ? "$failed failed\n" : "all passed\n";
exit( $failed ? 1 : 0 );
