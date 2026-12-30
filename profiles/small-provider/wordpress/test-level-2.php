<?php
/**
 * Tests for the parts of commonhold-level-2 that need no WordPress:
 *
 *     php test-level-2.php [folder with the test vectors of USP]
 *
 * The vectors are in tests/vectors/pop of the repository of USP.
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level2
 */

namespace Commonhold\Level2;

use Commonhold\Level1;
use Commonhold\Level1\Problem;

error_reporting( E_ALL );
set_error_handler(
	static function ( int $level, string $message, string $file, int $line ): bool {
		throw new \ErrorException( $message, 0, $level, $file, $line );
	}
);
require __DIR__ . '/commonhold-level-1/usp.php';
require __DIR__ . '/commonhold-level-2/proof.php';
require __DIR__ . '/commonhold-level-2/usp.php';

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

// --- JSON in one form (RFC 8785) ----------------------------------------------

foreach (
	array(
		'{"b":1,"a":[]}'                             => '{"a":[],"b":1}',
		'{"a":{},"":null}'                           => '{"":null,"a":{}}',
		'{"10":1,"9":2,"1":3}'                       => '{"1":3,"10":1,"9":2}',
		'["\u20ac","\/","\u001f","\u2028","\ud83d\ude00"]' => "[\"\u{20ac}\",\"/\",\"\\u001f\",\"\u{2028}\",\"\u{1f600}\"]",
		// By UTF-16 the emoji comes before U+FB33. By UTF-8 it would come after it.
		'{"\ufb33":1,"\ud83d\ude00":2,"\u20ac":3}'   => "{\"\u{20ac}\":3,\"\u{1f600}\":2,\"\u{fb33}\":1}",
		'[1.0,0.5,-0.0,1e21,1e20,1e-6,1e-7,333333333.33333329,4.50,2e-3,-1.5e300]' => '[1,0.5,0,1e+21,100000000000000000000,0.000001,1e-7,333333333.3333333,4.5,0.002,-1.5e+300]',
		'[true,false,null,9007199254740991]'         => '[true,false,null,9007199254740991]',
	) as $from => $to
) {
	$same( $to, canonical( json_decode( $from ) ), "canonical $from" );
}
$same( 'validation_error', $code( static function () { canonical( json_decode( '[9007199254740993]' ) ); } ), 'number too large' );

// --- Proofs ---------------------------------------------------------------------

$pair   = sodium_crypto_sign_seed_keypair( str_repeat( "\x07", 32 ) );
$public = sodium_crypto_sign_publickey( $pair );
$jwk    = array( 'kty' => 'OKP', 'crv' => 'Ed25519', 'x' => base64( $public ) );
$agent  = thumbprint( $public );
$here   = 'https://salon.example/.well-known/usp';
$now    = 1800000000;
$args   = json_decode( '{"service_id":"service-1","buyer":{"first_name":"Dora"},"_meta":{"usp":{"profile":"https://agent.example/p.json","authorization":{"mechanism":"platform_key_pop"}}}}' );
$sign   = static function ( array $claims = array(), array $header = array() ) use ( $pair, $jwk, $here, $now, $args ): string {
	$claims += array( 'usp_m' => 'usp_bookings_create', 'aud' => $here, 'usp_p' => digest( $args ), 'iat' => $now, 'jti' => 'once-only-1' );
	$text    = base64( json_encode( $header + array( 'typ' => 'usp-pop+jwt', 'alg' => 'EdDSA', 'jwk' => $jwk ) ) ) . '.' . base64( json_encode( array_filter( $claims, static function ( $claim ) { return null !== $claim; } ) ) );
	return $text . '.' . base64( sodium_crypto_sign_detached( $text, sodium_crypto_sign_secretkey( $pair ) ) );
};
$check  = static function ( $proof, ?string $credential = null, ?string $bound = null, ?\stdClass $with = null ) use ( $code, $here, $now, $args ): string {
	return $code( static function () use ( $proof, $credential, $bound, $with, $here, $now, $args ) { verify( $proof, 'usp_bookings_create', $with ?? $args, $here, $now, $credential, $bound ); } );
};

$same( array( 'agent' => $agent, 'once' => 'once-only-1' ), verify( $sign(), 'usp_bookings_create', $args, $here, $now ), 'good proof' );
$same( true, isset( $args->_meta->usp->authorization ), 'the arguments stay as they were' );
$same( 'none', $check( $sign( array( 'iat' => $now - 60, 'nonce' => 'n' ), array( 'kid' => 'x' ) ) ), 'a kid is ignored' );
$hash = base64( hash( 'sha256', 'bsc_secret', true ) );
$same( 'none', $check( $sign( array( 'ath' => $hash ) ), 'bsc_secret', $agent ), 'proof with a credential' );
$same( 'pop_key_mismatch', $check( $sign( array( 'ath' => $hash ) ), 'bsc_secret', str_repeat( 'A', 43 ) ), 'credential of another key' );
$same( 'pop_proof_missing', $check( null, 'bsc_secret', $agent ), 'credential without a proof' );
$changed                    = json_decode( json_encode( $args ) );
$changed->buyer->first_name = 'Eve';
$same( 'pop_proof_invalid', $check( $sign(), null, null, $changed ), 'changed arguments' );
$good = $sign();
foreach (
	array(
		'no proof at all'       => array( '', 'pop_proof_missing' ),
		'not a text'            => array( array( 'x' ), 'pop_proof_invalid' ),
		'not a JWS'             => array( 'abc', 'pop_proof_invalid' ),
		'four parts'            => array( $good . '.x', 'pop_proof_invalid' ),
		'too long'              => array( $good . str_repeat( 'A', PROOF_LENGTH ), 'pop_proof_invalid' ),
		'padding'               => array( $good . '=', 'pop_proof_invalid' ),
		'changed signature'     => array( substr( $good, 0, -10 ) . 'AAAAAAAAAA', 'pop_proof_invalid' ),
		'proof for REST'        => array( $sign( array(), array( 'typ' => 'dpop+jwt' ) ), 'pop_proof_invalid' ),
		'critical header'       => array( $sign( array(), array( 'crit' => array( 'x' ), 'x' => 1 ) ), 'pop_proof_invalid' ),
		'unknown claim'         => array( $sign( array( 'exp' => $now + 60 ) ), 'pop_proof_invalid' ),
		'alg none'              => array( $sign( array(), array( 'alg' => 'none' ) ), 'pop_proof_invalid' ),
		'other curve'           => array( $sign( array(), array( 'jwk' => array( 'crv' => 'X25519' ) + $jwk ) ), 'pop_proof_invalid' ),
		'private key sent'      => array( $sign( array(), array( 'jwk' => $jwk + array( 'd' => 'x' ) ) ), 'pop_proof_invalid' ),
		'short key'             => array( $sign( array(), array( 'jwk' => array( 'x' => 'AAAA' ) + $jwk ) ), 'pop_proof_invalid' ),
		'key that is a list'    => array( $sign( array(), array( 'jwk' => array( 'x' => array() ) + $jwk ) ), 'pop_proof_invalid' ),
		'other business'        => array( $sign( array( 'aud' => 'https://other.example/.well-known/usp' ) ), 'pop_proof_invalid' ),
		'other tool'            => array( $sign( array( 'usp_m' => 'usp_bookings_cancel' ) ), 'pop_proof_invalid' ),
		'no hash'               => array( $sign( array( 'usp_p' => null ) ), 'pop_proof_invalid' ),
		'ath without credential' => array( $sign( array( 'ath' => $hash ) ), 'pop_proof_invalid' ),
		'too old'               => array( $sign( array( 'iat' => $now - 61 ) ), 'pop_proof_invalid' ),
		'from the future'       => array( $sign( array( 'iat' => $now + 61 ) ), 'pop_proof_invalid' ),
		'time as a text'        => array( $sign( array( 'iat' => (string) $now ) ), 'pop_proof_invalid' ),
		'no jti'                => array( $sign( array( 'jti' => null ) ), 'pop_proof_invalid' ),
	) as $name => list( $proof, $expected )
) {
	$same( $expected, $check( $proof ), $name );
}
$same( 'pop_proof_invalid', $check( $sign(), 'bsc_secret', $agent ), 'credential without its hash' );

// --- Orders -----------------------------------------------------------------------

$dora = array( 'first_name' => ' Dora ', 'last_name' => "O'Neill-Weiß", 'email' => 'dora@example.org', 'phone_number' => '+49 30 555' );
$same( array( 'first_name' => 'Dora' ) + $dora, buyer( $dora + array( 'extra' => 1 ) ), 'person' );
foreach ( array( 'J. R.', '李', 'Anna Maria 2', 'St. John' ) as $name ) {
	$same( 'none', $code( static function () use ( $dora, $name ) { buyer( array( 'first_name' => $name ) + $dora ); } ), "name $name" );
}
foreach (
	array(
		array( 'first_name' => 'Win at evil.example' ), array( 'first_name' => 'https://x' ), array( 'first_name' => '<b>x</b>' ), array( 'first_name' => '' ), array( 'last_name' => null ), array( 'last_name' => "a\nb" ), array( 'last_name' => str_repeat( 'a', 61 ) ),
		array( 'email' => 'dora' ), array( 'email' => "a@b.example\nBcc: c@d.example" ), array( 'email' => array( 'a@b.example' ) ), array( 'phone_number' => 'call me' ),
		array( 'email' => '"<script>alert(1)</script>"@b.example' ), array( 'email' => '"a b"@b.example' ),
	) as $wrong
) {
	$same( 'validation_error', $code( static function () use ( $dora, $wrong ) { buyer( $wrong + $dora ); } ), 'person ' . json_encode( $wrong ) );
}
$same( 'validation_error', $code( static function () { buyer( 'Dora' ); } ), 'person that is a text' );
$same( 'a b c', plain( "a\n<script>b</script>\tc", 20 ), 'plain text' );
$same( 'a x b 3', plain( 'a {{x}} b > 3', 20 ), 'text without brackets' );
$same( 'validation_error', $code( static function () { plain( str_repeat( 'a', 21 ), 20 ); } ), 'text too long' );
$same( 'https://agent.example/p.json', agent_address( 'https://agent.example/p.json' ), 'address of an agent' );
foreach ( array( null, 'http://agent.example/', 'https://a b/', 'https://u:p@agent.example/', "https://agent.example/\n", 'https://agent.example/<b>é', 'https://agent.example/<script>alert(1)</script>', 'https://agent.example/"onload=x', "https://agent.example/'x", 'https://agent.example/{{x}}' ) as $wrong ) {
	$same( 'invalid_profile_url', $code( static function () use ( $wrong ) { agent_address( $wrong ); } ), 'address ' . json_encode( $wrong ) );
}

$raw = array(
	'id' => 'service-1', 'name' => 'Haircut', 'description' => '', 'minutes' => 45, 'price' => '32.50', 'currency' => 'EUR', 'payment' => 'at_service', 'approval' => true,
	'cancel' => array( 'allowed' => true, 'until' => 'PT24H' ), 'move' => array( 'allowed' => false, 'until' => '' ), 'channel' => 'at_business_location',
);
$ask = static function ( array $input, array $service = array(), string $payment = 'at_service' ) use ( $code ): string {
	$service += array( 'channel' => array( 'type' => 'at_business_location' ), 'policies' => array( 'payment_timing' => 'at_service' ) );
	return $code( static function () use ( $input, $service, $payment ) { check_order( $input, $service, $payment ); } );
};
$same( 'none', $ask( array( 'party_size' => 1 ) ), 'order' );
$same( 'capacity_exceeded', $ask( array( 'party_size' => 2 ) ), 'two people' );
$same( 'validation_error', $ask( array( 'recipient' => array() ) ), 'for another person' );
$same( 'validation_error', $ask( array(), array( 'policies' => array( 'payment_timing' => 'at_booking' ) ) ), 'paid when booked' );
$same( 'validation_error', $ask( array(), array(), 'at_booking' ), 'paid when booked, but the price is not known' );
$same( 'validation_error', $ask( array(), array( 'channel' => array( 'type' => 'at_buyer_location' ) ) ), 'at the home of the person' );

$zone   = new \DateTimeZone( 'Europe/Berlin' );
$moment = new \DateTimeImmutable( '2027-01-05T10:00:00+01:00' );
$asked  = array();
$source = static function ( array $service, string $day ) use ( &$asked ): array {
	$asked[] = $day;
	return array( array( 'day' => $day, 'minute' => 540, 'staff' => 'staff-1', 'location' => array() ), array( 'day' => $day, 'minute' => 630, 'staff' => 'staff-1', 'location' => array() ) );
};
$find   = static function ( $id ) use ( $raw, $source, $zone, $moment ) {
	return find( $id, $raw, $source, $zone, $moment )['minute'] ?? null;
};
$same( 630, $find( 'service-1-20270105T1030-staff-1' ), 'free time' );
$same( null, $find( 'service-1-20270105T0900-staff-1' ), 'time that has passed' );
$same( null, $find( 'service-1-20270105T1030-staff-2' ), 'other staff' );
$same( null, $find( 'service-2-20270105T1030-staff-1' ), 'slot of another service' );
$asked = array();
foreach ( array( null, array(), 'x', 'service-1-20270231T1030-staff-1', 'service-1-20260105T1030-staff-1' ) as $wrong ) {
	$same( null, $find( $wrong ), 'slot ' . json_encode( $wrong ) );
}
$same( array(), $asked, 'impossible days are not looked up' );

$record = array(
	'id' => 'booking-7', 'number' => 7, 'service_id' => 'service-1', 'service_name' => 'Haircut', 'price' => array( 'amount' => 3250, 'currency' => 'EUR' ), 'buyer' => $dora, 'notes' => '',
	'mode' => 'manual', 'created' => $now, 'decide' => $now + 100,
);
$state  = array( 'status' => 'pending', 'day' => '2027-01-05', 'minute' => 630, 'minutes' => 45, 'staff' => 'staff-1', 'location' => array(), 'updated' => 0 );
$made   = booking( $record, $state, $zone );
$same( array( 'service-1-20270105T1030-staff-1', '2027-01-05T10:30:00+01:00', '2027-01-05T11:15:00+01:00' ), array( $made['slot']['id'], $made['slot']['start'], $made['slot']['end'] ), 'slot of a booking' );
$same( array( 'pending', 'manual', false, false ), array( $made['status'], $made['confirmation_mode'], isset( $made['booking_url'] ), isset( $made['notes'] ) ), 'booking' );
$same( array( 'status' => 'not_required', 'timing' => 'at_service', 'amount_due' => 0, 'amount' => 3250, 'currency' => 'EUR' ), $made['payment'], 'payment' );
$same( gmdate( DATE_RFC3339, $now + 100 ), $made['expires_at'], 'end of a request' );
$made = booking( array( 'ended' => 'buyer' ) + $record, array( 'status' => 'canceled' ) + $state, $zone );
$same( array( 'buyer', false ), array( $made['cancellation']['canceled_by'], isset( $made['expires_at'] ) ), 'cancelled booking' );

$error = rpc_error( new Problem( 'pop_proof_replayed: again' ) );
$same( array( 'code' => -32001, 'message' => 'again', 'data' => array( 'code' => 'pop_proof_replayed' ) ), $error, 'error of JSON-RPC' );
$same( null, rpc_error( new Problem( 'slot_unavailable: gone' ) ), 'a result is no error' );
$same( 'slot_unavailable', outcome( new Problem( 'slot_unavailable: gone' ) )['messages'][0]['code'], 'result' );
$file = profile( 'Salon', 'Europe/Berlin', 'EUR', 'https://salon.example/mcp' );
$same( array( 'platform_key_pop', 'booking_scoped_credential' ), $file['authorization']['accepted_mechanisms'], 'ways to prove who asks' );

// --- The test vectors of USP --------------------------------------------------------

$vectors = isset( $argv[1] ) ? glob( $argv[1] . '/*.json' ) : array();
foreach ( $vectors as $path ) {
	$vector = json_decode( file_get_contents( $path ) );
	if ( isset( $vector->canonicalization ) ) {
		$same( $vector->canonicalization->jcs, canonical( signed( $vector->canonicalization->params ) ), $vector->id );
		$same( $vector->canonicalization->usp_p, digest( $vector->canonicalization->params ), $vector->id );
		continue;
	}
	// The vectors name the call only by its hash, so the arguments are those of 001 and 002.
	$tool  = $vector->expected_claims->usp_m ?? 'usp_bookings_cancel';
	$given = json_decode( file_get_contents( $argv[1] . ( 'usp_bookings_create' === $tool ? '/001-jcs-nested-buyer.json' : '/002-jcs-meta-only.json' ) ) )->canonicalization->params;
	$found = $code(
		static function () use ( $vector, $tool, $given ) {
			verify( $vector->proof, $tool, $given, 'https://business.example.com/.well-known/usp', $vector->expected_claims->iat ?? 0, $vector->credential->value ?? null, $vector->credential->cnf->jkt ?? null );
		}
	);
	// A repeated proof is good on its own. The database of the website finds it.
	$same( 'accept' === $vector->expect || 'pop_proof_replayed' === $vector->reject_code ? 'none' : $vector->reject_code, $found, $vector->id );
}
if ( isset( $argv[1] ) ) {
	$same( true, count( $vectors ) > 0, 'vectors in ' . $argv[1] );
	echo count( $vectors ) . " test vectors of USP\n";
}

echo $failed ? "$failed failed\n" : "all passed\n";
exit( $failed ? 1 : 0 );
