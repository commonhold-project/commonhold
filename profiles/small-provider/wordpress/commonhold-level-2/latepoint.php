<?php
/**
 * Makes, reads and cancels bookings in the booking plugin LatePoint.
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level2
 */

namespace Commonhold\Level2;

use Commonhold\Level0;
use Commonhold\Level1\Problem;

defined( 'ABSPATH' ) || exit;

/**
 * Offers LatePoint if it is there and recognises customers by their email
 * address, which is its default. With the telephone number, a new customer could
 * be refused because the number is known, and the agent would learn that.
 *
 * @param array|null $source A booking system that another plugin has set.
 */
function latepoint( $source ) {
	if ( $source || ! class_exists( 'OsOrderIntentHelper' ) || ! class_exists( 'OsCartItemModel' ) ) {
		return $source;
	}
	$field = \OsAuthHelper::is_customer_auth_enabled() ? \OsAuthHelper::get_selected_customer_authentication_field_type() : \OsSettingsHelper::get_settings_value( 'default_contact_merge_behavior', 'email' );
	if ( 'phone' === $field ) {
		return $source;
	}
	return array(
		'book'   => __NAMESPACE__ . '\latepoint_book',
		'read'   => __NAMESPACE__ . '\latepoint_read',
		'cancel' => __NAMESPACE__ . '\latepoint_cancel',
	);
}
add_filter( 'commonhold_level_2_source', __NAMESPACE__ . '\latepoint' );

/**
 * Makes a booking the way LatePoint's own form does. It checks once more
 * whether the time is free, makes the order and tells staff and customer.
 *
 * Nobody has proved that the email address is theirs. So the answer must not
 * show whether it belongs to an earlier customer, and it has no link to the
 * customer's page, which shows whatever LatePoint knows, now and later.
 *
 * @param string $service The identifier of the service, such as service-1.
 * @param array  $free    A free time from level 1.
 * @param array  $buyer   The person.
 * @param string $notes   What staff should read.
 * @param bool   $approve Whether the business still has to approve it.
 * @return int|null The number of the booking, or null if the time is not free.
 * @throws Problem If LatePoint needs something else about the person.
 */
function latepoint_book( string $service, array $free, array $buyer, string $notes, bool $approve ): ?int {
	$person             = new \OsCustomerModel();
	$person->first_name = $buyer['first_name'];
	$person->last_name  = $buyer['last_name'];
	$person->phone      = $buyer['phone_number'] ?? '';
	// Everybody has to meet the rules for new customers, tried with an address that nobody has.
	$person->email = bin2hex( random_bytes( 16 ) ) . '@example.org';
	if ( ! $person->validate() ) {
		throw new Problem( 'validation_error: the booking system needs more about the person, such as a telephone number.' );
	}

	$model    = new \OsCustomerModel();
	$customer = $model->where( array( 'email' => $buyer['email'] ) )->set_limit( 1 )->get_results_as_models();
	if ( ! $customer ) {
		$customer        = $person;
		$customer->email = $buyer['email'];
		if ( ! $customer->save() ) {
			throw new Problem( 'server_error: the booking system could not store the person.' );
		}
		do_action( 'latepoint_customer_created', $customer );
	} else {
		// What LatePoint knows about this customer is not changed.
		$notes .= ' [Given for this booking: ' . $buyer['first_name'] . ' ' . $buyer['last_name'] . ', ' . ( $buyer['phone_number'] ?? 'no telephone number' ) . ']';
	}

	$number = static function ( string $id ): int {
		return (int) substr( $id, (int) strrpos( $id, '-' ) + 1 );
	};
	if ( isset( $free['location']['id'] ) ) {
		$location = $number( $free['location']['id'] );
	} else {
		$model    = new \OsLocationModel();
		$location = (int) $model->should_be_active()->get_results_as_models()[0]->id;
	}
	$item            = new \OsCartItemModel();
	$item->variant   = LATEPOINT_ITEM_VARIANT_BOOKING;
	$item->item_data = wp_json_encode(
		array(
			'id'              => '',
			'customer_id'     => $customer->id,
			'service_id'      => $number( $service ),
			'agent_id'        => $number( $free['staff'] ),
			'location_id'     => $location,
			'start_date'      => $free['day'],
			'start_time'      => $free['minute'],
			'total_attendees' => 1,
		) + ( $approve ? array( 'status' => LATEPOINT_BOOKING_STATUS_PENDING ) : array() )
	);

	$local                   = \OsPaymentsHelper::is_local_payments_enabled();
	$cart                    = new \OsCartModel();
	$cart->payment_time      = LATEPOINT_PAYMENT_TIME_LATER;
	$cart->payment_method    = $local ? LATEPOINT_PAYMENT_METHOD_LOCAL : 'other';
	$cart->payment_processor = $local ? 'latepoint' : 'other';
	$cart->payment_portion   = LATEPOINT_PAYMENT_PORTION_FULL;
	$cart->add_item( $item, false );

	$intent                        = new \OsOrderIntentModel();
	$intent->customer_id           = $customer->id;
	$intent->booking_form_page_url = home_url( '/' );
	$intent->restrictions_data     = '[]';
	$intent->presets_data          = '[]';
	$intent                        = \OsOrderIntentHelper::set_order_intent_data_from_cart( $intent, $cart );
	if ( ! $local ) {
		// Nothing is paid now. Otherwise LatePoint would refuse, because no way to pay is switched on.
		$intent->charge_amount = 0;
	}

	// LatePoint tells the staff as soon as it has saved the order, so the comment has to be there before.
	$comment = static function ( $order ) use ( $notes ) {
		$order->customer_comment = $notes;
		return $order;
	};
	add_filter( 'latepoint_before_order_save_from_order_intent', $comment );
	$order = $intent->save() ? $intent->convert_to_order() : false;
	remove_filter( 'latepoint_before_order_save_from_order_intent', $comment );
	if ( ! $order ) {
		return null;
	}
	$order    = new \OsOrderModel( $order );
	$bookings = $order->get_bookings_from_order_items( true );
	$booking  = $bookings ? reset( $bookings ) : null;
	if ( ! $booking || ! $booking->id ) {
		return null;
	}
	return (int) $booking->id;
}

/**
 * What LatePoint says about a booking now, or null if it was deleted.
 *
 * @param int $number The number of the booking.
 */
function latepoint_read( int $number ): ?array {
	$booking = new \OsBookingModel( $number );
	if ( ! $booking->id ) {
		return null;
	}
	$status    = array(
		LATEPOINT_BOOKING_STATUS_APPROVED        => 'confirmed',
		LATEPOINT_BOOKING_STATUS_CANCELLED       => 'canceled',
		LATEPOINT_BOOKING_STATUS_NO_SHOW         => 'no_show',
		LATEPOINT_BOOKING_STATUS_COMPLETED       => 'completed',
	);
	$locations = new \OsLocationModel();
	$locations = $locations->should_be_active()->get_results_as_models();
	$location  = count( $locations ) > 1 ? new \OsLocationModel( $booking->location_id ) : null;
	$updated   = \DateTimeImmutable::createFromFormat( LATEPOINT_DATETIME_DB_FORMAT, (string) $booking->updated_at, new \DateTimeZone( 'UTC' ) );
	return array(
		'status'   => $status[ $booking->status ] ?? 'pending',
		'day'      => $booking->start_date,
		'minute'   => (int) $booking->start_time,
		'minutes'  => (int) $booking->end_time - (int) $booking->start_time + ( $booking->end_date > $booking->start_date ? 1440 : 0 ),
		'staff'    => 'staff-' . (int) $booking->agent_id,
		'location' => $location ? array( 'id' => 'location-' . (int) $location->id, 'name' => Level0\text( $location->name ) ) : array(),
		'updated'  => $updated ? $updated->getTimestamp() : 0,
	);
}

/**
 * Cancels a booking, if the rules for customers allow it.
 *
 * @param int    $number The number of the booking.
 * @param string $by     'buyer' or 'system', which has no rules to follow.
 * @return bool Whether it was cancelled.
 */
function latepoint_cancel( int $number, string $by ): bool {
	$booking = new \OsBookingModel( $number );
	return $booking->id && ( 'buyer' !== $by || \OsCustomerHelper::can_cancel_booking( $booking ) ) && $booking->update_status( LATEPOINT_BOOKING_STATUS_CANCELLED );
}

/**
 * Counts requests that wait for an answer as taken, for LatePoint's own form
 * too. LatePoint itself leaves such a time free unless its settings say otherwise.
 *
 * @param array  $periods The periods that are taken.
 * @param object $filter  What LatePoint is looking for.
 */
function latepoint_waiting( $periods, $filter ) {
	if ( ! is_array( $periods ) || ! is_open() ) {
		return $periods;
	}
	$last = $filter->date_to ? $filter->date_to : $filter->date_from;
	foreach ( open_bookings() as $record ) {
		$booking = 'manual' === $record['mode'] && $record['decide'] > time() ? new \OsBookingModel( $record['number'] ) : null;
		if ( $booking && LATEPOINT_BOOKING_STATUS_PENDING === $booking->status && ( ! $filter->date_from || ( $booking->start_date >= $filter->date_from && $booking->start_date <= $last ) ) ) {
			$periods[] = \LatePoint\Misc\BookedPeriod::create_from_booking_model( $booking );
		}
	}
	return $periods;
}
add_filter( 'latepoint_get_booked_periods', __NAMESPACE__ . '\latepoint_waiting', 10, 2 );

/**
 * LatePoint's own form takes the lock too, before it checks whether a time is
 * free. If it does not get the lock in time, it goes on as it would without
 * this plugin.
 */
function latepoint_lock(): void {
	if ( is_open() ) {
		lock( 10 );
	}
}
add_action( 'latepoint_order_intent_processing', __NAMESPACE__ . '\latepoint_lock' );

/** And gives it back when the booking was made or refused. */
function latepoint_unlock(): void {
	if ( is_open() ) {
		unlock();
	}
}
add_action( 'latepoint_order_created', __NAMESPACE__ . '\latepoint_unlock', 1000 );
add_action( 'latepoint_order_intent_new', __NAMESPACE__ . '\latepoint_unlock' );
add_action( 'latepoint_order_intent_failed', __NAMESPACE__ . '\latepoint_unlock' );
