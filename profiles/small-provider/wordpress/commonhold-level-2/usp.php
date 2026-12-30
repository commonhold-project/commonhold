<?php
/**
 * Bookings in the terms of the Universal Scheduling Protocol (USP), version
 * 2026-08-20. Nothing here needs WordPress.
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level2
 */

namespace Commonhold\Level2;

use Commonhold\Level1;
use Commonhold\Level1\Problem;

const USP_SITE = 'https://usp-protocol.dev/';

/** Problems with the request itself, and the number that JSON-RPC has for them. */
const PROTOCOL_ERRORS = array(
	'validation_error'        => -32602,
	'invalid_profile_url'     => -32602,
	'booking_not_found'       => -32602,
	'service_not_found'       => -32602,
	'idempotency_conflict'    => -32602,
	'authentication_required' => -32006,
	'pop_proof_missing'       => -32001,
	'pop_proof_invalid'       => -32001,
	'pop_key_mismatch'        => -32001,
	'pop_proof_replayed'      => -32001,
	'rate_limited'            => -32007,
	'service_unavailable'     => -32009,
	'server_error'            => -32603,
);

/** Results that the person can act on, and how. They are answers and not errors. */
const OUTCOMES = array(
	'slot_unavailable'         => 'recoverable',
	'capacity_exceeded'        => 'recoverable',
	'cancellation_not_allowed' => 'requires_buyer_review',
	'invalid_transition'       => 'unrecoverable',
);

/**
 * A problem as the error of JSON-RPC, or null if it is a result.
 *
 * @param Problem $problem The problem.
 */
function rpc_error( Problem $problem ): ?array {
	list( $code, $text ) = explode( ': ', $problem->getMessage(), 2 );
	return isset( PROTOCOL_ERRORS[ $code ] ) ? array( 'code' => PROTOCOL_ERRORS[ $code ], 'message' => $text, 'data' => array( 'code' => $code ) ) : null;
}

/**
 * A problem as the answer to a call that was understood.
 *
 * @param Problem $problem The problem.
 */
function outcome( Problem $problem ): array {
	list( $code, $text ) = explode( ': ', $problem->getMessage(), 2 );
	return array(
		'usp'      => Level1\envelope( 'bookings' ),
		'messages' => array( array( 'type' => 'error', 'code' => $code, 'content' => $text, 'severity' => OUTCOMES[ $code ] ) ),
	);
}

/**
 * The address that an agent gives for itself. It says nothing about who the
 * agent is, so it is only read and never fetched. Staff see it, so it may only
 * have characters that belong in an address (RFC 3986).
 *
 * @param mixed $address The address.
 * @throws Problem If it is not an address with https.
 */
function agent_address( $address ): string {
	if ( ! is_string( $address ) || strlen( $address ) > 300 || ! preg_match( '@^https://[a-z0-9.-]+(?::\d+)?(?:/[a-z0-9._~:/?#\[\]\@!$&()*+,;=%-]*)?$@iD', $address ) || ! filter_var( $address, FILTER_VALIDATE_URL ) ) {
		throw new Problem( 'invalid_profile_url: _meta.usp.profile has to be the https address of your profile.' );
	}
	return $address;
}

/**
 * The person that an appointment is for. A name may not hold an address or
 * anything else that does not belong in a name, because the booking system can
 * send it on by email.
 *
 * @param mixed $person What was sent.
 * @return array{first_name: string, last_name: string, email: string, phone_number?: string}
 * @throws Problem If something is missing or wrong.
 */
function buyer( $person ): array {
	$result = array();
	foreach ( array( 'first_name', 'last_name' ) as $field ) {
		$value = is_array( $person ) && is_string( $person[ $field ] ?? null ) ? trim( $person[ $field ] ) : '';
		if ( ! preg_match( '/^[\p{L}\p{M}][\p{L}\p{M}\p{N} \'’.\-]{0,59}$/uD', $value ) || preg_match( '/\p{L}{2,}\.\p{L}{2,}/u', $value ) ) {
			throw new Problem( 'validation_error: buyer.' . $field . ' is missing, or has characters that do not belong in a name.' );
		}
		$result[ $field ] = $value;
	}
	$email = is_string( $person['email'] ?? null ) ? $person['email'] : '';
	// The filter alone also accepts "<b>"@example.org with the quotation marks.
	if ( strlen( $email ) > 100 || ! preg_match( '/^[a-z0-9._%+-]+@[a-z0-9.-]+$/iD', $email ) || ! filter_var( $email, FILTER_VALIDATE_EMAIL ) ) {
		throw new Problem( 'validation_error: buyer.email is missing or is not an email address.' );
	}
	$result['email'] = $email;
	if ( isset( $person['phone_number'] ) ) {
		if ( ! is_string( $person['phone_number'] ) || ! preg_match( '@^\+?[0-9][0-9 ()./-]{4,28}$@D', $person['phone_number'] ) ) {
			throw new Problem( 'validation_error: buyer.phone_number is not a telephone number.' );
		}
		$result['phone_number'] = $person['phone_number'];
	}
	return $result;
}

/**
 * Text of a person without markup, line breaks and the brackets that booking
 * systems use for placeholders in their messages.
 *
 * @param mixed $text   What was sent.
 * @param int   $length The longest that is allowed.
 * @throws Problem If it is too long or not a text.
 */
function plain( $text, int $length ): string {
	if ( null === $text ) {
		return '';
	}
	$clean = is_string( $text ) ? preg_replace( '/[\p{C}\s]+/u', ' ', str_replace( array( '<', '>', '{', '}' ), '', strip_tags( $text ) ) ) : null;
	if ( null === $clean || strlen( $clean ) > $length ) {
		throw new Problem( 'validation_error: a text is longer than ' . $length . ' bytes, or not a text.' );
	}
	return trim( $clean );
}

/**
 * Refuses what this endpoint cannot do, rather than leaving it out silently.
 *
 * @param array  $input   What was sent.
 * @param array  $service The service in the terms of USP.
 * @param string $payment What the booking system says about paying. Level 1 names
 *                        no payment in advance when it does not know the price.
 * @throws Problem If the service or a wish is not possible.
 */
function check_order( array $input, array $service, string $payment ): void {
	if ( 1 !== ( $input['party_size'] ?? 1 ) ) {
		throw new Problem( 'capacity_exceeded: an appointment is for one person.' );
	}
	foreach ( array( 'hold_id', 'recipient', 'booking_question_submissions', 'booking_question_assessment_token' ) as $field ) {
		if ( isset( $input[ $field ] ) ) {
			throw new Problem( 'validation_error: ' . $field . ' is not supported here. Leave it out, or write it in notes.' );
		}
	}
	if ( 'at_service' !== $payment || 'at_service' !== $service['policies']['payment_timing'] ) {
		throw new Problem( 'validation_error: this service has to be paid when it is booked. That is only possible on the website of the business.' );
	}
	if ( 'at_business_location' !== $service['channel']['type'] ) {
		throw new Problem( 'validation_error: the business comes to its customers for this service. That can only be booked on its website.' );
	}
}

/**
 * The free time with this identifier, or null if it is not free or not real.
 *
 * @param mixed              $id      The identifier of the slot.
 * @param array              $service A service of the booking system.
 * @param callable           $source  Gets a service and a day and returns the free times.
 * @param \DateTimeZone      $zone    The time zone of the business.
 * @param \DateTimeImmutable $now     The present moment.
 */
function find( $id, array $service, callable $source, \DateTimeZone $zone, \DateTimeImmutable $now ): ?array {
	if ( ! is_string( $id ) || ! preg_match( '/-(\d{4})(\d\d)(\d\d)T\d{4}(?:-|$)/D', $id, $match ) || ! checkdate( (int) $match[2], (int) $match[3], (int) $match[1] ) ) {
		return null;
	}
	$day = "$match[1]-$match[2]-$match[3]";
	if ( $day < $now->setTimezone( $zone )->format( 'Y-m-d' ) ) {
		return null;
	}
	foreach ( $source( $service, $day ) as $free ) {
		$slot = Level1\slot( $service, $free, $zone );
		if ( $slot && $slot['id'] === $id && new \DateTimeImmutable( $slot['start'] ) > $now ) {
			return $free;
		}
	}
	return null;
}

/**
 * A booking in the terms of USP.
 *
 * @param array         $record What was stored when it was made.
 * @param array         $state  What the booking system says now.
 * @param \DateTimeZone $zone   The time zone of the business.
 */
function booking( array $record, array $state, \DateTimeZone $zone ): array {
	$slot   = Level1\slot( array( 'id' => $record['service_id'], 'minutes' => $state['minutes'] ), $state, $zone );
	$result = array(
		'id'                => $record['id'],
		'service_id'        => $record['service_id'],
		'service_name'      => $record['service_name'],
		'slot'              => array_intersect_key( (array) $slot, array_flip( array( 'id', 'start', 'end', 'duration' ) ) ),
		'buyer'             => $record['buyer'],
		'party_size'        => 1,
		'status'            => $state['status'],
		'confirmation_mode' => $record['mode'],
		'payment'           => array( 'status' => 'not_required', 'timing' => 'at_service', 'amount_due' => 0 ),
		'created_at'        => gmdate( DATE_RFC3339, $record['created'] ),
		'updated_at'        => gmdate( DATE_RFC3339, max( $record['created'], $state['updated'] ) ),
	);
	foreach ( array( 'resources', 'location' ) as $part ) {
		if ( isset( $slot[ $part ] ) ) {
			$result[ $part ] = $slot[ $part ];
		}
	}
	if ( '' !== $record['notes'] ) {
		$result['notes'] = $record['notes'];
	}
	if ( isset( $record['price']['amount'] ) ) {
		$result['payment'] += array( 'amount' => $record['price']['amount'], 'currency' => $record['price']['currency'] );
	}
	if ( 'pending' === $state['status'] ) {
		$result['messages'] = array( array( 'type' => 'info', 'code' => 'approval_needed', 'content' => 'The business has to approve this booking. Until then it is not certain. Without an answer it ends at the time in expires_at.' ) );
		$result            += array( 'expires_at' => gmdate( DATE_RFC3339, $record['decide'] ) );
	}
	if ( 'canceled' === $state['status'] ) {
		$result['cancellation'] = array( 'canceled_by' => $record['ended'] ?? 'business' );
	}
	return $result;
}

/**
 * The file at /.well-known/usp, which says where to book and how to prove who asks.
 *
 * @param string $name     The name of the business.
 * @param string $zone     Its time zone.
 * @param string $currency Its currency.
 * @param string $endpoint The address of the endpoint.
 */
function profile( string $name, string $zone, string $currency, string $endpoint ): array {
	$capabilities = array();
	foreach ( array( 'catalog' => '3-service-catalog', 'availability' => '4-availability', 'bookings' => '5-booking-lifecycle' ) as $capability => $section ) {
		$capabilities[ 'dev.usp-protocol.services.' . $capability ] = array(
			array(
				'version' => Level1\USP_VERSION,
				'spec'    => USP_SITE . 'specification#' . $section,
				'schema'  => USP_SITE . 'schemas/services/' . ( 'bookings' === $capability ? 'booking' : $capability ) . '.json',
			),
		);
	}
	return array(
		'usp'           => array(
			'version'      => Level1\USP_VERSION,
			'services'     => array(
				'dev.usp-protocol.services' => array(
					array(
						'version'   => Level1\USP_VERSION,
						'transport' => 'mcp',
						'endpoint'  => $endpoint,
						'spec'      => USP_SITE . 'specification',
						'schema'    => USP_SITE . 'openrpc/usp-mcp.json',
					),
				),
			),
			'capabilities' => $capabilities,
			'business'     => array( 'name' => $name, 'timezone' => $zone, 'currency' => $currency ),
		),
		'authorization' => array(
			'privileged_operations_require_authentication' => true,
			'accepted_mechanisms' => array( 'platform_key_pop', 'booking_scoped_credential' ),
		),
	);
}
