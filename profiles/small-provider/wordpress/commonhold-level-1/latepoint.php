<?php
/**
 * Reads services and free times from the booking plugin LatePoint.
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level1
 */

namespace Commonhold\Level1;

defined( 'ABSPATH' ) || exit;

const LATEPOINT_SLOTS = 'latepoint/get-available-slots';

/**
 * Offers LatePoint as the source if it is there and lets agents ask.
 *
 * @param array|null $source A source that another plugin has set.
 */
function latepoint( $source ) {
	if ( $source || ! class_exists( 'OsServiceModel' ) || ! function_exists( 'wp_has_ability' ) || ! wp_has_ability( LATEPOINT_SLOTS ) ) {
		return $source;
	}
	return array(
		'services' => __NAMESPACE__ . '\latepoint_services',
		'free'     => __NAMESPACE__ . '\latepoint_free',
	);
}
add_filter( 'commonhold_level_1_source', __NAMESPACE__ . '\latepoint' );

/** The services that LatePoint shows to customers. Group services are left out. */
function latepoint_services(): array {
	$model    = new \OsServiceModel();
	$services = array();
	$times    = \OsPaymentsHelper::get_enabled_payment_times();
	$online   = ! empty( $times[ LATEPOINT_PAYMENT_TIME_NOW ] ) && empty( $times[ LATEPOINT_PAYMENT_TIME_LATER ] );
	foreach ( $model->should_be_active()->should_not_be_hidden()->order_by( 'order_number asc, name asc' )->get_results_as_models() as $item ) {
		if ( $item->is_group_service() || (int) $item->duration < 1 ) {
			continue;
		}
		$services[] = array(
			'id'           => 'service-' . (int) $item->id,
			'name'         => \Commonhold\Level0\text( $item->name ),
			'description'  => \Commonhold\Level0\text( $item->short_description ),
			'minutes'      => (int) $item->duration,
			'price'        => $item->charge_amount,
			'price_min'    => $item->price_min,
			'price_max'    => $item->price_max,
			'deposit'      => $item->deposit_amount,
			'payment'      => $online ? ( (float) $item->deposit_amount > 0 ? 'deposit_required' : 'at_booking' ) : 'at_service',
			'approval'     => LATEPOINT_BOOKING_STATUS_APPROVED !== $item->get_default_booking_status(),
			'cancellation' => latepoint_rule( 'allow_customer_booking_cancellation', 'limit_when_customer_can_cancel', 'cancellation_limit' ),
			'rescheduling' => apply_filters( 'latepoint_is_feature_reschedule_available', false ) ? latepoint_rule( 'allow_customer_booking_reschedule', 'limit_when_customer_can_reschedule', 'reschedule_limit' ) : array( 'allowed' => false, 'until' => '' ),
		);
	}
	return $services;
}

/**
 * Whether customers can do something online, and until when.
 *
 * @param string $allowed The setting that allows it.
 * @param string $limited The setting that limits it.
 * @param string $limit   The start of the names of the two settings with the limit.
 */
function latepoint_rule( string $allowed, string $limited, string $limit ): array {
	$units = array( 'minute' => 'PT%dM', 'hour' => 'PT%dH', 'day' => 'P%dD' );
	$unit  = $units[ \OsSettingsHelper::get_settings_value( $limit . '_unit' ) ] ?? '';
	$value = (int) \OsSettingsHelper::get_settings_value( $limit . '_value' );
	return array(
		'allowed' => \OsSettingsHelper::is_on( $allowed ),
		'until'   => \OsSettingsHelper::is_on( $limited ) && $unit && $value > 0 ? sprintf( $unit, $value ) : '',
	);
}

/**
 * The free times of one day, for each location and member of staff.
 *
 * @param array  $service A service from latepoint_services().
 * @param string $day     The day.
 * @throws Problem If LatePoint gives no answer.
 */
function latepoint_free( array $service, string $day ): array {
	static $locations = null;
	if ( null === $locations ) {
		$model     = new \OsLocationModel();
		$locations = $model->should_be_active()->get_results_as_models();
	}
	$result = array();
	foreach ( $locations as $location ) {
		$answer = wp_get_ability( LATEPOINT_SLOTS )->execute(
			array(
				'service_id'  => (int) substr( $service['id'], strlen( 'service-' ) ),
				'date'        => $day,
				'location_id' => (int) $location->id,
			)
		);
		if ( is_wp_error( $answer ) ) {
			throw new Problem( 'service_unavailable: the booking system gave no answer.' );
		}
		foreach ( $answer['slots'] as $slot ) {
			$result[] = array(
				'day'      => $day,
				'minute'   => (int) $slot['start_time'],
				'staff'    => 'staff-' . (int) $slot['agent_id'],
				'location' => count( $locations ) > 1 ? array( 'id' => 'location-' . (int) $location->id, 'name' => \Commonhold\Level0\text( $location->name ) ) : array(),
			);
		}
	}
	return $result;
}
