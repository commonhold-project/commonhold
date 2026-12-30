<?php
/**
 * Checks the proof of a key that an agent sends with a booking: the mechanism
 * "platform_key_pop" of the Universal Scheduling Protocol (USP), version
 * 2026-08-20, sections 9.2.2 and 10.1.6. Nothing here needs WordPress.
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level2
 */

namespace Commonhold\Level2;

use Commonhold\Level1\Problem;

const PROOF_WINDOW = 60;
const PROOF_LENGTH = 4096;

/**
 * Bytes as base64url without padding.
 *
 * @param string $bytes The bytes.
 */
function base64( string $bytes ): string {
	return rtrim( strtr( base64_encode( $bytes ), '+/', '-_' ), '=' );
}

/**
 * The bytes in a base64url text, or null. Only the one correct spelling counts,
 * because a key with two spellings would be two agents.
 *
 * @param mixed $text The text.
 */
function unbase64( $text ): ?string {
	$bytes = is_string( $text ) ? base64_decode( strtr( $text, '-_', '+/' ), true ) : false;
	return false !== $bytes && base64( $bytes ) === $text ? $bytes : null;
}

/**
 * A number as JavaScript writes it, which is what RFC 8785 asks for.
 *
 * @param float $value The number.
 */
function number( float $value ): string {
	if ( 0.0 === $value ) {
		return '0';
	}
	$text = '';
	for ( $digits = 0; $digits < 17; $digits++ ) {
		$text = sprintf( '%.' . $digits . 'e', abs( $value ) );
		if ( (float) $text === abs( $value ) ) {
			break;
		}
	}
	list( $mantissa, $exponent ) = explode( 'e', $text );
	$digits = rtrim( str_replace( '.', '', $mantissa ), '0' );
	$point  = (int) $exponent + 1;
	$length = strlen( $digits );
	if ( $point > 21 || $point < -5 ) {
		$result = $digits[0] . ( $length > 1 ? '.' . substr( $digits, 1 ) : '' ) . 'e' . ( $point > 0 ? '+' : '-' ) . abs( $point - 1 );
	} elseif ( $point <= 0 ) {
		$result = '0.' . str_repeat( '0', -$point ) . $digits;
	} elseif ( $length <= $point ) {
		$result = str_pad( $digits, $point, '0' );
	} else {
		$result = substr( $digits, 0, $point ) . '.' . substr( $digits, $point );
	}
	return ( $value < 0 ? '-' : '' ) . $result;
}

/**
 * JSON in the one form of RFC 8785, so that both sides hash the same bytes.
 *
 * @param mixed $value A value from json_decode() with objects.
 * @throws Problem If it has a number that JavaScript cannot hold.
 */
function canonical( $value ): string {
	if ( $value instanceof \stdClass ) {
		$members = array();
		foreach ( get_object_vars( $value ) as $name => $member ) {
			$members[ (string) $name . "\0" ] = $member;
		}
		// The order is that of UTF-16. It differs from UTF-8 only for U+E000 to U+FFFF.
		uksort(
			$members,
			static function ( string $a, string $b ): int {
				return strcmp( strtr( $a, "\xEE\xEF", "\xFE\xFF" ), strtr( $b, "\xEE\xEF", "\xFE\xFF" ) );
			}
		);
		$parts = array();
		foreach ( $members as $name => $member ) {
			$parts[] = canonical( substr( $name, 0, -1 ) ) . ':' . canonical( $member );
		}
		return '{' . implode( ',', $parts ) . '}';
	}
	if ( is_array( $value ) ) {
		return '[' . implode( ',', array_map( __NAMESPACE__ . '\canonical', $value ) ) . ']';
	}
	if ( is_int( $value ) && abs( $value ) > 9007199254740991 ) {
		throw new Problem( 'validation_error: a number is too large.' );
	}
	return is_float( $value ) ? number( $value ) : json_encode( $value, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_LINE_TERMINATORS );
}

/**
 * The arguments of a tool without the proof itself. Everything else is signed.
 *
 * @param \stdClass $arguments The arguments as they were sent.
 */
function signed( \stdClass $arguments ): \stdClass {
	$arguments = clone $arguments;
	if ( isset( $arguments->_meta->usp ) && $arguments->_meta instanceof \stdClass && $arguments->_meta->usp instanceof \stdClass ) {
		$arguments->_meta      = clone $arguments->_meta;
		$arguments->_meta->usp = clone $arguments->_meta->usp;
		unset( $arguments->_meta->usp->authorization );
	}
	return $arguments;
}

/**
 * The hash of the signed arguments.
 *
 * @param \stdClass $arguments The arguments as they were sent.
 */
function digest( \stdClass $arguments ): string {
	return base64( hash( 'sha256', canonical( signed( $arguments ) ), true ) );
}

/**
 * The name of a key (RFC 7638). It is also the name of the agent.
 *
 * @param string $key The 32 bytes of an Ed25519 key.
 */
function thumbprint( string $key ): string {
	return base64( hash( 'sha256', '{"crv":"Ed25519","kty":"OKP","x":"' . base64( $key ) . '"}', true ) );
}

/**
 * Checks a proof and returns who sent it. The caller still has to make sure
 * that the proof was not used before.
 *
 * @param mixed       $proof      The proof.
 * @param string      $tool       The tool that was called.
 * @param \stdClass   $arguments  The arguments as they were sent.
 * @param string      $audience   The address of the USP file of this business.
 * @param int         $now        The present moment.
 * @param string|null $credential The credential of the booking, if there is one already.
 * @param string|null $bound      The name of the key that the credential belongs to.
 * @return array{agent: string, once: string} The name of the key, and what makes the proof unique.
 * @throws Problem If the proof does not hold.
 */
function verify( $proof, string $tool, \stdClass $arguments, string $audience, int $now, ?string $credential = null, ?string $bound = null ): array {
	if ( null === $proof || '' === $proof ) {
		throw new Problem( 'pop_proof_missing: this needs a proof of your key in _meta.usp.authorization.proof (platform_key_pop).' );
	}
	$parts = is_string( $proof ) && strlen( $proof ) <= PROOF_LENGTH ? explode( '.', $proof ) : array();
	$bytes = array_map( __NAMESPACE__ . '\unbase64', $parts );
	if ( 3 !== count( $parts ) || in_array( null, $bytes, true ) ) {
		throw new Problem( 'pop_proof_invalid: the proof is not a compact JWS.' );
	}
	$header = json_decode( $bytes[0] );
	$claims = json_decode( $bytes[1] );
	// USP, section 10.1.6: a member that it does not have is refused, and "kid" is ignored.
	if ( array_diff_key( (array) $header, array_flip( array( 'typ', 'alg', 'jwk', 'kid' ) ) ) || array_diff_key( (array) $claims, array_flip( array( 'usp_m', 'aud', 'usp_p', 'iat', 'jti', 'ath', 'nonce' ) ) ) ) {
		throw new Problem( 'pop_proof_invalid: the proof has a member that USP does not have.' );
	}
	if ( ! $header instanceof \stdClass || 'usp-pop+jwt' !== ( $header->typ ?? null ) ) {
		throw new Problem( 'pop_proof_invalid: the header of the proof needs typ usp-pop+jwt, alg and jwk.' );
	}
	$jwk = $header->jwk ?? null;
	if ( 'EdDSA' !== ( $header->alg ?? null ) || ! $jwk instanceof \stdClass || 'OKP' !== ( $jwk->kty ?? null ) || 'Ed25519' !== ( $jwk->crv ?? null ) || property_exists( $jwk, 'd' ) ) {
		throw new Problem( 'pop_proof_invalid: the key has to be a public Ed25519 key, with alg EdDSA and without the private part.' );
	}
	$key = unbase64( $jwk->x ?? null );
	if ( null === $key || SODIUM_CRYPTO_SIGN_PUBLICKEYBYTES !== strlen( $key ) || SODIUM_CRYPTO_SIGN_BYTES !== strlen( $bytes[2] ) ) {
		throw new Problem( 'pop_proof_invalid: the key or the signature has the wrong length.' );
	}
	$agent = thumbprint( $key );
	if ( null !== $bound && ! hash_equals( $bound, $agent ) ) {
		throw new Problem( 'pop_key_mismatch: the credential belongs to another key.' );
	}
	try {
		$valid = sodium_crypto_sign_verify_detached( $bytes[2], $parts[0] . '.' . $parts[1], $key );
	} catch ( \SodiumException $exception ) {
		$valid = false;
	}
	if ( ! $valid || ! $claims instanceof \stdClass ) {
		throw new Problem( 'pop_proof_invalid: the signature is wrong.' );
	}
	if ( ( $claims->aud ?? null ) !== $audience ) {
		throw new Problem( 'pop_proof_invalid: aud has to be ' . $audience . '.' );
	}
	if ( ( $claims->usp_m ?? null ) !== $tool || ( $claims->usp_p ?? null ) !== digest( $arguments ) ) {
		throw new Problem( 'pop_proof_invalid: usp_m or usp_p does not match this call.' );
	}
	if ( ( $claims->ath ?? null ) !== ( null === $credential ? null : base64( hash( 'sha256', $credential, true ) ) ) ) {
		throw new Problem( 'pop_proof_invalid: ath has to be the hash of the credential, and is left out when there is none.' );
	}
	if ( ! is_int( $claims->iat ?? null ) || abs( $now - $claims->iat ) > PROOF_WINDOW ) {
		throw new Problem( 'pop_proof_invalid: iat is more than ' . PROOF_WINDOW . ' seconds from the time here, which is ' . $now . '.' );
	}
	if ( ! is_string( $claims->jti ?? null ) || strlen( $claims->jti ) < 8 ) {
		throw new Problem( 'pop_proof_invalid: jti has to be a new, random text for every proof.' );
	}
	return array( 'agent' => $agent, 'once' => $claims->jti );
}
