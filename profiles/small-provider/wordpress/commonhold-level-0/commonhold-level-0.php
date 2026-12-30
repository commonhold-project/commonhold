<?php
/**
 * Plugin Name:       Commonhold Level 0
 * Description:       Publishes who you are, what you offer and when you are open in a form that agents can read. No external calls.
 * Version:           0.1.0
 * Requires at least: 6.5
 * Requires PHP:      7.4
 * Author:            The Commonhold contributors
 * License:           Apache-2.0
 * License URI:       https://www.apache.org/licenses/LICENSE-2.0
 * Text Domain:       commonhold-level-0
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level0
 */

namespace Commonhold\Level0;

defined( 'ABSPATH' ) || exit;

require_once __DIR__ . '/description.php';

const OPTION    = 'commonhold_level_0';
const PAGE      = 'commonhold-level-0';
const DOCUMENTS = array(
	'catalogue'   => array( '.well-known/ai-catalog.json', 'application/ai-catalog+json' ),
	'description' => array( 'business.jsonld', 'application/ld+json' ),
);

// --- Publishing --------------------------------------------------------------

/** The stored form. */
function stored(): array {
	return clean( get_option( OPTION, array() ) );
}

/** Whether the provider wants the files published and nothing is missing. */
function is_published(): bool {
	$data = stored();
	return $data['publish'] && ! missing( $data, home_url( '/' ) );
}

/**
 * The address of a document. Without permalinks the web server does not pass
 * unknown paths to WordPress, so the document then has a query in its address.
 *
 * @param string $name A key of DOCUMENTS.
 */
function address( string $name ): string {
	return get_option( 'permalink_structure' ) ? home_url( '/' . DOCUMENTS[ $name ][0] ) : add_query_arg( PAGE, $name, home_url( '/' ) );
}

/**
 * Answers a request for one of the documents.
 *
 * @param \WP $wp The request.
 */
function serve( \WP $wp ): void {
	$name = '';
	foreach ( DOCUMENTS as $key => $document ) {
		// phpcs:ignore WordPress.Security.NonceVerification.Recommended -- a public document.
		if ( $wp->request === $document[0] || ( $_GET[ PAGE ] ?? null ) === $key ) {
			$name = $key;
		}
	}
	if ( '' === $name || ! is_published() ) {
		return;
	}
	$data = stored();
	$home = home_url( '/' );
	if ( 'catalogue' === $name ) {
		$value = catalogue( $data, $home, address( 'description' ), (int) get_option( OPTION . '_updated' ) );
		/**
		 * Filters the catalogue, for example to add entries of other plugins.
		 *
		 * @param array $value The catalogue.
		 */
		$value = apply_filters( 'commonhold_level_0_catalogue', $value );
	} else {
		$value = description( $data, $home );
	}
	status_header( 200 );
	header( 'Content-Type: ' . DOCUMENTS[ $name ][1] );
	header( 'Access-Control-Allow-Origin: *' );
	header( 'Cache-Control: public, max-age=3600' );
	header( 'X-Content-Type-Options: nosniff' );
	echo wp_json_encode( $value, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE );
	exit;
}
add_action( 'parse_request', __NAMESPACE__ . '\serve' );

/** Leads from the home page to the catalogue. */
function link_catalogue(): void {
	if ( is_front_page() && is_published() ) {
		printf( '<link rel="ai-catalog" type="application/ai-catalog+json" href="%s">' . "\n", esc_url( address( 'catalogue' ) ) );
	}
}
add_action( 'wp_head', __NAMESPACE__ . '\link_catalogue' );

/**
 * [commonhold_business] shows the same data to people, so that the website and
 * the files cannot say different things.
 */
function show(): string {
	$data = stored();
	if ( '' === $data['name'] ) {
		return '';
	}
	$html  = '<div class="commonhold-business"><p><strong>' . esc_html( $data['name'] ) . '</strong>';
	$html .= '' !== $data['town'] ? '<br>' . esc_html( $data['town'] ) : '';
	$html .= '' !== $data['telephone'] ? '<br><a href="' . esc_url( 'tel:' . preg_replace( '/[^\d+]/', '', $data['telephone'] ) ) . '">' . esc_html( $data['telephone'] ) . '</a>' : '';
	$html .= '' !== $data['email'] ? '<br><a href="' . esc_url( 'mailto:' . $data['email'] ) . '">' . esc_html( $data['email'] ) . '</a>' : '';
	$html .= '' !== $data['area'] ? '<br>' . esc_html__( 'Service area', 'commonhold-level-0' ) . ': ' . esc_html( $data['area'] ) : '';
	$html .= '' !== $data['vat'] ? '<br>' . esc_html__( 'VAT number', 'commonhold-level-0' ) . ': ' . esc_html( $data['vat'] ) : '';
	$html .= '</p>';
	if ( $data['hours'] ) {
		$html .= '<table><caption>' . esc_html__( 'Opening hours', 'commonhold-level-0' ) . '</caption>';
		foreach ( $data['hours'] as $day => $periods ) {
			$times = array();
			foreach ( $periods as $period ) {
				$times[] = $period['opens'] . '–' . $period['closes'];
			}
			$html .= '<tr><th scope="row">' . esc_html( day_name( $day ) ) . '</th><td>' . esc_html( implode( ', ', $times ) ) . '</td></tr>';
		}
		$html .= '</table>';
	}
	if ( $data['offers'] ) {
		$html .= '<table><caption>' . esc_html__( 'Offers', 'commonhold-level-0' ) . '</caption>';
		foreach ( $data['offers'] as $offer ) {
			$price = '' !== $offer['price'] ? number_format_i18n( (float) $offer['price'], 2 ) . ' ' . $data['currency'] : '';
			$html .= '<tr><th scope="row">' . esc_html( $offer['name'] ) . '</th><td>' . esc_html( $price ) . '</td></tr>';
		}
		$html .= '</table>';
	}
	return $html . '</div>';
}
add_shortcode( 'commonhold_business', __NAMESPACE__ . '\show' );

/**
 * The name of a day in the language of the website.
 *
 * @param string $day One of DAYS.
 */
function day_name( string $day ): string {
	global $wp_locale;
	return $wp_locale->get_weekday( ( array_search( $day, DAYS, true ) + 1 ) % 7 );
}

// --- The form ----------------------------------------------------------------

/** The kinds that the form offers. Others can be stored by a program. */
function kinds(): array {
	return array(
		'LocalBusiness'               => __( 'Local business, other', 'commonhold-level-0' ),
		'Organization'                => __( 'Organisation, other', 'commonhold-level-0' ),
		'Person'                      => __( 'Freelancer or private person', 'commonhold-level-0' ),
		'NGO'                         => __( 'Association or charity', 'commonhold-level-0' ),
		'GovernmentOffice'            => __( 'Public office', 'commonhold-level-0' ),
		'AccountingService'           => __( 'Accountant or tax adviser', 'commonhold-level-0' ),
		'Bakery'                      => __( 'Bakery', 'commonhold-level-0' ),
		'BeautySalon'                 => __( 'Beauty salon', 'commonhold-level-0' ),
		'BikeStore'                   => __( 'Bicycle shop', 'commonhold-level-0' ),
		'BookStore'                   => __( 'Book shop', 'commonhold-level-0' ),
		'CafeOrCoffeeShop'            => __( 'Café', 'commonhold-level-0' ),
		'AutoRepair'                  => __( 'Car repair', 'commonhold-level-0' ),
		'ClothingStore'               => __( 'Clothes shop', 'commonhold-level-0' ),
		'Dentist'                     => __( 'Dentist', 'commonhold-level-0' ),
		'Physician'                   => __( 'Doctor', 'commonhold-level-0' ),
		'Electrician'                 => __( 'Electrician', 'commonhold-level-0' ),
		'Florist'                     => __( 'Florist', 'commonhold-level-0' ),
		'GeneralContractor'           => __( 'Builder', 'commonhold-level-0' ),
		'HairSalon'                   => __( 'Hairdresser', 'commonhold-level-0' ),
		'HVACBusiness'                => __( 'Heating and air conditioning', 'commonhold-level-0' ),
		'Hotel'                       => __( 'Hotel', 'commonhold-level-0' ),
		'HousePainter'                => __( 'House painter', 'commonhold-level-0' ),
		'HomeAndConstructionBusiness' => __( 'Other building trade', 'commonhold-level-0' ),
		'LegalService'                => __( 'Law firm', 'commonhold-level-0' ),
		'Optician'                    => __( 'Optician', 'commonhold-level-0' ),
		'Physiotherapy'               => __( 'Physiotherapy', 'commonhold-level-0' ),
		'Plumber'                     => __( 'Plumber', 'commonhold-level-0' ),
		'Restaurant'                  => __( 'Restaurant', 'commonhold-level-0' ),
		'RoofingContractor'           => __( 'Roofer', 'commonhold-level-0' ),
		'Store'                       => __( 'Shop, other', 'commonhold-level-0' ),
		'VacationRental'              => __( 'Holiday home', 'commonhold-level-0' ),
		'VeterinaryCare'              => __( 'Veterinary practice', 'commonhold-level-0' ),
	);
}

/**
 * What a code from clean() or missing() means.
 *
 * @param string $code The code.
 */
function meaning( string $code ): string {
	$texts = array(
		'kind'      => __( 'the kind of business', 'commonhold-level-0' ),
		'name'      => __( 'the name', 'commonhold-level-0' ),
		'town'      => __( 'the town', 'commonhold-level-0' ),
		'country'   => __( 'the country, as two letters such as DE', 'commonhold-level-0' ),
		'contact'   => __( 'an email address or a telephone number', 'commonhold-level-0' ),
		'offers'    => __( 'at least one offer', 'commonhold-level-0' ),
		'https'     => __( 'a website address that starts with https://', 'commonhold-level-0' ),
		'queries'   => __( 'a second search phrase, or none', 'commonhold-level-0' ),
		'email'     => __( 'the email address', 'commonhold-level-0' ),
		'telephone' => __( 'the telephone number', 'commonhold-level-0' ),
		'price'     => __( 'a price; write a number such as 32 or 32.50', 'commonhold-level-0' ),
		'offer'     => __( 'a price without the name of an offer', 'commonhold-level-0' ),
		'hours'     => __( 'opening hours; each period needs two different times', 'commonhold-level-0' ),
	);
	return $texts[ $code ] ?? $code;
}

/** Registers the option with its cleaning. */
function register(): void {
	register_setting(
		PAGE,
		OPTION,
		array(
			'type'              => 'array',
			'sanitize_callback' => __NAMESPACE__ . '\save',
			'show_in_rest'      => false,
		)
	);
}
add_action( 'admin_init', __NAMESPACE__ . '\register' );

/**
 * Cleans the form and notes when the entry in the catalogue changed.
 *
 * @param mixed $input What the form sent.
 */
function save( $input ): array {
	$problems = array();
	$new      = clean( $input, $problems );
	$old      = stored();
	$home     = home_url( '/' );
	$changed  = description( $new, $home ) !== description( $old, $home ) || queries( $new ) !== queries( $old );
	if ( $changed || ! get_option( OPTION . '_updated' ) ) {
		update_option( OPTION . '_updated', time(), false );
	}
	foreach ( $problems as $code ) {
		/* translators: %s: a value of the form */
		add_settings_error( OPTION, $code, sprintf( __( 'Not saved: %s.', 'commonhold-level-0' ), meaning( $code ) ) );
	}
	return $new;
}

/** Adds the page to the settings menu. */
function menu(): void {
	$title = __( 'Business description', 'commonhold-level-0' );
	add_options_page( $title, $title, 'manage_options', PAGE, __NAMESPACE__ . '\form' );
}
add_action( 'admin_menu', __NAMESPACE__ . '\menu' );

/**
 * One text field in a row of the form.
 *
 * @param array  $data  The stored form.
 * @param string $key   The key in the form.
 * @param string $label The label.
 * @param string $hint  What to write.
 * @param string $type  The type of the field.
 */
function field( array $data, string $key, string $label, string $hint = '', string $type = 'text' ): void {
	printf(
		'<tr><th scope="row"><label for="level0-%1$s">%2$s</label></th><td><input class="regular-text" id="level0-%1$s" name="%3$s[%1$s]" type="%4$s" value="%5$s" maxlength="%6$d">%7$s</td></tr>',
		esc_attr( $key ),
		esc_html( $label ),
		esc_attr( OPTION ),
		esc_attr( $type ),
		esc_attr( $data[ $key ] ),
		(int) MAX_LENGTH,
		$hint ? '<p class="description">' . esc_html( $hint ) . '</p>' : ''
	);
}

/** The page with the form. */
function form(): void {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	$data = stored();
	if ( ! get_option( OPTION ) ) {
		$data['name'] = text( get_bloginfo( 'name' ) );
	}
	$missing = missing( $data, home_url( '/' ) );
	echo '<div class="wrap"><h1>' . esc_html( get_admin_page_title() ) . '</h1>';
	echo '<p>' . esc_html__( 'Agents such as AI assistants can read this description of your business. Write only what your website says too. With the shortcode [commonhold_business] a page shows the same data.', 'commonhold-level-0' ) . '</p>';
	if ( is_published() ) {
		echo '<div class="notice notice-success inline"><p>' . esc_html__( 'Published:', 'commonhold-level-0' );
		foreach ( array_keys( DOCUMENTS ) as $name ) {
			printf( ' <a href="%1$s">%1$s</a>', esc_url( address( $name ) ) );
		}
		echo '</p></div>';
	} elseif ( $missing ) {
		echo '<div class="notice notice-warning inline"><p>' . esc_html__( 'Not published. Still missing:', 'commonhold-level-0' ) . '</p><ul class="ul-disc">';
		foreach ( $missing as $code ) {
			echo '<li>' . esc_html( meaning( $code ) ) . '</li>';
		}
		echo '</ul></div>';
	} else {
		echo '<div class="notice notice-info inline"><p>' . esc_html__( 'Complete, but not published yet.', 'commonhold-level-0' ) . '</p></div>';
	}

	echo '<form method="post" action="options.php">';
	settings_fields( PAGE );
	echo '<table class="form-table" role="presentation"><tr><th scope="row"><label for="level0-kind">' . esc_html__( 'Kind', 'commonhold-level-0' ) . '</label></th><td>';
	echo '<select id="level0-kind" name="' . esc_attr( OPTION ) . '[kind]"><option value="">' . esc_html__( 'Please choose', 'commonhold-level-0' ) . '</option>';
	$kinds = kinds();
	if ( '' !== $data['kind'] ) {
		$kinds += array( $data['kind'] => $data['kind'] );
	}
	foreach ( $kinds as $kind => $label ) {
		echo '<option value="' . esc_attr( $kind ) . '"' . selected( $data['kind'], $kind, false ) . '>' . esc_html( $label ) . '</option>';
	}
	echo '</select></td></tr>';
	field( $data, 'name', __( 'Name', 'commonhold-level-0' ) );
	field( $data, 'town', __( 'Town', 'commonhold-level-0' ), __( 'The street is not asked for, because it can be a private home.', 'commonhold-level-0' ) );
	field( $data, 'country', __( 'Country', 'commonhold-level-0' ), __( 'Two letters, for example DE, AT or CH.', 'commonhold-level-0' ) );
	field( $data, 'email', __( 'Email', 'commonhold-level-0' ), __( 'Email or telephone is needed. Both become public.', 'commonhold-level-0' ), 'email' );
	field( $data, 'telephone', __( 'Telephone', 'commonhold-level-0' ), '', 'tel' );
	field( $data, 'area', __( 'Service area', 'commonhold-level-0' ), __( 'Only if you go to your customers, for example "Leipzig and 30 km around".', 'commonhold-level-0' ) );
	field( $data, 'vat', __( 'VAT number', 'commonhold-level-0' ) );
	echo '</table>';

	echo '<h2>' . esc_html__( 'Offers', 'commonhold-level-0' ) . '</h2><p>' . esc_html__( 'Leave the price empty if it depends on the job. For more rows, save first.', 'commonhold-level-0' ) . '</p>';
	echo '<p><label>' . esc_html__( 'Currency', 'commonhold-level-0' ) . ' <select name="' . esc_attr( OPTION ) . '[currency]">';
	foreach ( CURRENCIES as $currency ) {
		echo '<option' . selected( $data['currency'], $currency, false ) . '>' . esc_html( $currency ) . '</option>';
	}
	echo '</select></label></p><table class="widefat striped" style="max-width:50em"><thead><tr><th>' . esc_html__( 'Offer', 'commonhold-level-0' ) . '</th><th>' . esc_html__( 'Price', 'commonhold-level-0' ) . '</th></tr></thead>';
	$rows = min( MAX_OFFERS, count( $data['offers'] ) + 5 );
	for ( $i = 0; $i < $rows; $i++ ) {
		$offer = $data['offers'][ $i ] ?? array( 'name' => '', 'price' => '' );
		$name  = OPTION . "[offers][$i]";
		printf(
			'<tr><td><input class="large-text" aria-label="%1$s" name="%2$s[name]" value="%3$s" maxlength="%4$d"></td><td><input class="small-text" style="width:7em" inputmode="decimal" aria-label="%5$s" name="%2$s[price]" value="%6$s"></td></tr>',
			/* translators: %d: the number of a row */
			esc_attr( sprintf( __( 'Offer %d', 'commonhold-level-0' ), $i + 1 ) ),
			esc_attr( $name ),
			esc_attr( $offer['name'] ),
			(int) MAX_LENGTH,
			/* translators: %d: the number of a row */
			esc_attr( sprintf( __( 'Price of offer %d', 'commonhold-level-0' ), $i + 1 ) ),
			esc_attr( $offer['price'] )
		);
	}
	echo '</table>';

	echo '<h2>' . esc_html__( 'Opening hours', 'commonhold-level-0' ) . '</h2><p>' . esc_html__( 'Leave a day empty if you are closed. The second pair is for the time after a break.', 'commonhold-level-0' ) . '</p><table>';
	foreach ( DAYS as $day ) {
		echo '<tr><th scope="row" style="text-align:left">' . esc_html( day_name( $day ) ) . '</th>';
		for ( $i = 0; $i < 2; $i++ ) {
			echo '<td>';
			foreach ( array( 'opens' => __( 'opens', 'commonhold-level-0' ), 'closes' => __( 'closes', 'commonhold-level-0' ) ) as $key => $label ) {
				printf(
					'<input type="time" aria-label="%s" name="%s" value="%s"> ',
					esc_attr( day_name( $day ) . ' ' . $label . ' ' . ( $i + 1 ) ),
					esc_attr( OPTION . "[hours][$day][$i][$key]" ),
					esc_attr( $data['hours'][ $day ][ $i ][ $key ] ?? '' )
				);
			}
			echo '</td>';
		}
		echo '</tr>';
	}
	echo '</table>';

	echo '<h2><label for="level0-queries">' . esc_html__( 'Search phrases', 'commonhold-level-0' ) . '</label></h2>';
	echo '<p>' . esc_html__( 'Two to five questions that your customers would ask, one per line. Without any, they are made from your offers and your town.', 'commonhold-level-0' ) . '</p>';
	echo '<textarea id="level0-queries" class="large-text" style="max-width:50em" rows="5" name="' . esc_attr( OPTION ) . '[queries]">' . esc_textarea( implode( "\n", $data['queries'] ) ) . '</textarea>';
	echo '<p><label><input type="checkbox" name="' . esc_attr( OPTION ) . '[publish]" value="1"' . checked( $data['publish'], true, false ) . '> ' . esc_html__( 'Publish the description', 'commonhold-level-0' ) . '</label></p>';
	submit_button();
	echo '</form></div>';
}

/**
 * A link to the form in the list of plugins.
 *
 * @param string[] $links The links of this plugin.
 */
function plugin_links( array $links ): array {
	$url = admin_url( 'options-general.php?page=' . PAGE );
	return array_merge( array( '<a href="' . esc_url( $url ) . '">' . esc_html__( 'Settings', 'commonhold-level-0' ) . '</a>' ), $links );
}
add_filter( 'plugin_action_links_' . plugin_basename( __FILE__ ), __NAMESPACE__ . '\plugin_links' );

/** Removes what the plugin stored. */
function uninstall(): void {
	delete_option( OPTION );
	delete_option( OPTION . '_updated' );
}
register_uninstall_hook( __FILE__, __NAMESPACE__ . '\uninstall' );
