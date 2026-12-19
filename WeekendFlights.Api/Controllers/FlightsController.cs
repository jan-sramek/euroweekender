using Microsoft.AspNetCore.Mvc;
using WeekendFlights.Api.Contracts;
using WeekendFlights.Application.Interfaces;
using WeekendFlights.Application.Models;
using WeekendFlights.Application.Services;

namespace WeekendFlights.Api.Controllers;

[ApiController]
[Route("api/flights")]
public class FlightsController(
    IFlightRepository flightRepository,
    IFlightBookingLinkService bookingLinkService) : ControllerBase
{
    [HttpGet]
    [ProducesResponseType(typeof(PagedFlightsDto), StatusCodes.Status200OK)]
    public async Task<ActionResult<PagedFlightsDto>> GetAsync(
        [FromQuery] string? cityCodeFrom,
        [FromQuery] string? cityCodeTo,
        [FromQuery] DateTime? departFromUtc,
        [FromQuery] DateTime? departToUtc,
        [FromQuery] int? nightsInDest = null,
        [FromQuery] double? priceFrom = null,
        [FromQuery] double? priceTo = null,
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = 20,
        [FromQuery] bool includeTotal = false,
        CancellationToken cancellationToken = default)
    {
        page = Math.Max(1, page);
        pageSize = Math.Clamp(pageSize, 1, 1000);
        var skip = (page - 1) * pageSize;

        var (items, total) = await flightRepository.GetFlightsAsync(
            cityCodeFrom,
            cityCodeTo,
            departFromUtc,
            departToUtc,
            skip,
            pageSize,
            includeTotal,
            nightsInDest,
            priceFrom,
            priceTo,
            cancellationToken);

        var dtos = items.Select(ToDto).ToList();
        return Ok(new PagedFlightsDto(dtos, total, page, pageSize));
    }

    /// <summary>
    /// Re-search Kiwi for this stored itinerary and redirect to the live booking page.
    /// Stored deep links expire; this issues a fresh booking_token at click time.
    /// </summary>
    [HttpGet("{id:int}/booking")]
    public async Task<IActionResult> BookingAsync(
        int id,
        [FromQuery] string? locale = "en",
        [FromQuery] int passengers = 1,
        CancellationToken cancellationToken = default)
    {
        var result = await bookingLinkService.ResolveAsync(id, locale, passengers, cancellationToken);
        if (result is null || string.IsNullOrWhiteSpace(result.Url))
            return NotFound();

        Response.Headers["X-Booking-Target"] = result.ItineraryMatch ? "itinerary" : "search-fallback";
        return Redirect(result.Url);
    }

    private static FlightSearchDto ToDto(FlightListItem f) => new(
        f.Id,
        f.CountryTo,
        f.CountryFrom,
        f.DeepLink,
        f.FareAdults,
        f.NightsInDest,
        f.Price,
        f.TechnicalStops,
        f.TechnicalStopsReturn,
        f.DurationDeparture,
        f.DurationReturn,
        f.FlyTo,
        f.FlyFrom,
        f.CityFrom,
        f.CityTo,
        f.CityCodeFrom,
        f.CityCodeTo,
        f.LocalArrival,
        f.LocalDeparture,
        f.LocalReturnDeparture,
        f.LocalReturnArrival,
        f.AvailabilitySeats);
}
